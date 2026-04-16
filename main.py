import os
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

import streamlit as st
import cv2
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.metrics.pairwise import cosine_similarity
import mediapipe as mp
import matplotlib.pyplot as plt

from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

from Database import create_db, mark_attendance, get_attendance
from auth import login

# ================= INIT =================
create_db()

# ================= LOGIN =================
st.sidebar.title("🔐 Login")
username = st.sidebar.text_input("Username")
password = st.sidebar.text_input("Password", type="password")

if not login(username, password):
    st.warning("Login Required (admin / admin123)")
    st.stop()

st.success("✅ Logged in")

# ================= LOAD MODEL =================
@st.cache_resource
def load_model():
    return MobileNetV2(weights='imagenet', include_top=False, pooling='avg')

model = load_model()

# ================= LOAD DATA =================
def load_data():
    if os.path.exists("embeddings.npy"):
        try:
            embeddings = np.load("embeddings.npy")
        except:
            embeddings = np.empty((0, 1280))
    else:
        embeddings = np.empty((0, 1280))

    if os.path.exists("names.npy"):
        try:
            names = np.load("names.npy")
        except:
            names = np.array([])
    else:
        names = np.array([])

    return embeddings, names

embeddings, names = load_data()

# ================= MEDIAPIPE =================
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

# HAND
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1)
mp_draw = mp.solutions.drawing_utils

# ================= FACE DETECTOR =================
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
)

# ================= UI =================
st.title("🎓 Smart AI Attendance System")
menu = st.sidebar.selectbox("Menu", ["➕ Register Face", "📷 Attendance", "📊 Dashboard"])

# ================= FUNCTIONS =================
def get_embedding(face):
    face = cv2.resize(face, (224,224))
    face = preprocess_input(np.expand_dims(face, axis=0))
    return model.predict(face, verbose=0)[0]

def count_fingers(hand_landmarks):
    fingers = []
    tips = [4, 8, 12, 16, 20]

    # Thumb
    if hand_landmarks.landmark[tips[0]].x < hand_landmarks.landmark[tips[0]-1].x:
        fingers.append(1)
    else:
        fingers.append(0)

    # Other fingers
    for i in range(1, 5):
        if hand_landmarks.landmark[tips[i]].y < hand_landmarks.landmark[tips[i]-2].y:
            fingers.append(1)
        else:
            fingers.append(0)

    return sum(fingers)

# ================= REGISTER =================
if menu == "➕ Register Face":
    st.subheader("Register New Face")
    name_input = st.text_input("Enter Name")

    if st.button("Capture & Save"):
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        cap.release()

        if not ret:
            st.error("Camera error")
        else:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)

            if len(faces) == 0:
                st.warning("No face detected")
            else:
                (x,y,w,h) = faces[0]
                face = frame[y:y+h, x:x+w]

                emb = get_embedding(face)

                if len(embeddings) == 0:
                    embeddings_new = np.array([emb])
                    names_new = np.array([name_input])
                else:
                    embeddings_new = np.vstack([embeddings, emb])
                    names_new = np.append(names, name_input)

                np.save("embeddings.npy", embeddings_new)
                np.save("names.npy", names_new)

                st.success(f"{name_input} registered successfully ✅")

# ================= ATTENDANCE =================
elif menu == "📷 Attendance":

    run = st.button("Start Camera")
    stop = st.button("Stop Camera")

    frame_window = st.image([])
    marked = set()

    if run:
        cap = cv2.VideoCapture(0)

        while cap.isOpened():
            if stop:
                break

            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.resize(frame, (640, 480))
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # ===== HAND DETECTION =====
            result = hands.process(rgb)
            gesture_ok = False

            if result.multi_hand_landmarks:
                for handLms in result.multi_hand_landmarks:
                    mp_draw.draw_landmarks(frame, handLms, mp_hands.HAND_CONNECTIONS)
                    fingers = count_fingers(handLms)

                    if fingers == 5:
                        gesture_ok = True
                        cv2.putText(frame, "Gesture OK ✋", (10,40),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0),2)
                    else:
                        cv2.putText(frame, "Show Open Palm ✋", (10,40),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,255),2)

            # ===== FACE DETECTION =====
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)

            for (x,y,w,h) in faces:
                face = frame[y:y+h, x:x+w]

                try:
                    emb = get_embedding(face)
                except:
                    continue

                if len(embeddings) > 0:
                    sims = cosine_similarity([emb], embeddings)[0]
                    idx = np.argmax(sims)

                    if sims[idx] > 0.6:
                        name = names[idx]
                    else:
                        name = "Unknown"
                else:
                    name = "Unknown"

                # ===== FINAL CONDITION =====
                if name != "Unknown" and gesture_ok and name not in marked:
                    time = datetime.now().strftime("%H:%M:%S")
                    mark_attendance(name, time)
                    marked.add(name)
                    st.toast(f"{name} marked present")

                cv2.putText(frame, name, (x,y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0),2)

            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_window.image(frame)

        cap.release()

# ================= DASHBOARD =================
elif menu == "📊 Dashboard":
    data = get_attendance()
    df = pd.DataFrame(data, columns=["Name","Time"])

    st.dataframe(df)

    if not df.empty:
        count = df["Name"].value_counts()

        fig, ax = plt.subplots()
        count.plot(kind="bar", ax=ax)
        st.pyplot(fig)
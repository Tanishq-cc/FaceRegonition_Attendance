import cv2
import face_recognition
import pickle
import numpy as np
from datetime import datetime

with open("encodings/face_encodings.pkl", "rb") as f:
    known_encodings = pickle.load(f)

cap = cv2.VideoCapture(0)

print("Starting Face Recognition...")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    face_locations = face_recognition.face_locations(rgb_frame)
    face_encs = face_recognition.face_encodings(rgb_frame, face_locations)

    for face_encoding, face_location in zip(face_encs, face_locations):
        matches = []
        student_id = "Unknown"
        confidence = 0

        for sid, enc_list in known_encodings.items():
            distances = face_recognition.face_distance(enc_list, face_encoding)
            min_dist = np.min(distances)

            if min_dist < 0.5:
                student_id = sid
                confidence = round((1 - min_dist) * 100, 2)
                break

        top, right, bottom, left = face_location
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.putText(
            frame,
            f"{student_id} ({confidence}%)",
            (left, top - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 0, 0),
            2,
        )

    cv2.imshow("Attendance System", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

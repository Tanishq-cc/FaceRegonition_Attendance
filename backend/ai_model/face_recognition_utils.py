import face_recognition
import numpy as np
import pickle

ENCODING_FILE = "ai_model/encodings/face_encodings.pkl"

def recognize_face(frame):
    with open(ENCODING_FILE, "rb") as f:
        known_encodings = pickle.load(f)

    rgb = frame[:, :, ::-1]
    locations = face_recognition.face_locations(rgb)
    encodings = face_recognition.face_encodings(rgb, locations)

    for encoding in encodings:
        for student_id, enc_list in known_encodings.items():
            distances = face_recognition.face_distance(enc_list, encoding)
            min_dist = np.min(distances)

            if min_dist < 0.5:
                confidence = round((1 - min_dist) * 100, 2)
                return student_id, confidence

    return None, 0

import face_recognition
import os
import pickle

dataset_dir = "dataset"
encodings = {}
names = []

for student_id in os.listdir(dataset_dir):
    student_folder = os.path.join(dataset_dir, student_id)
    if not os.path.isdir(student_folder):
        continue

    for image_name in os.listdir(student_folder):
        image_path = os.path.join(student_folder, image_name)
        image = face_recognition.load_image_file(image_path)

        face_locations = face_recognition.face_locations(image)
        face_encs = face_recognition.face_encodings(image, face_locations)

        for encoding in face_encs:
            encodings.setdefault(student_id, []).append(encoding)
            names.append(student_id)

with open("encodings/face_encodings.pkl", "wb") as f:
    pickle.dump(encodings, f)

print("Face encodings saved successfully!")

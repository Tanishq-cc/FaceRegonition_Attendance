def generate_face_encoding(image_path):
    import face_recognition

    image = face_recognition.load_image_file(image_path)
    locations = face_recognition.face_locations(image)

    if len(locations) != 1:
        return None

    encoding = face_recognition.face_encodings(image, locations)[0]
    return encoding

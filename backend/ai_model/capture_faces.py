import cv2
import os

student_id = input("Enter Student ID: ")
dataset_path = f"dataset/{student_id}"

if not os.path.exists(dataset_path):
    os.makedirs(dataset_path)

cap = cv2.VideoCapture(0)
count = 0

print("Press 'q' to stop capturing...")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    cv2.imshow("Face Capture", frame)

    if count % 5 == 0:
        img_path = f"{dataset_path}/{count}.jpg"
        cv2.imwrite(img_path, frame)
        print(f"Saved {img_path}")

    count += 1

    if cv2.waitKey(1) & 0xFF == ord('q') or count >= 50:
        break

cap.release()
cv2.destroyAllWindows()

import cv2
import face_recognition
import numpy as np

from services.db_service import DatabaseService
from services.user_service import UserService


class FaceRecognizer:
    def __init__(self, db: DatabaseService, tolerance=0.6):
        self.db = db
        self.tolerance = tolerance
        self.load_known_encodings()

    # --------------------------------------------
    # Load encodings from database
    # --------------------------------------------
    def load_known_encodings(self):
        rows = self.db.fetchall("SELECT user_id, embedding FROM Faces")

        self.known_ids = []
        self.known_encodings = []

        for uid, emb in rows:
            self.known_ids.append(uid)
            self.known_encodings.append(np.frombuffer(emb, dtype=np.float64))

        print(f"[INFO] Loaded {len(self.known_ids)} known encodings.")

    # --------------------------------------------
    # Main recognition function
    # --------------------------------------------
    def recognize(self, frame, haar_boxes):
        h_img, w_img = frame.shape[:2]
        fr_boxes = []

        # --- FIXED: Convert Haar → FR bounding box + expand 20% ---
        for (x, y, w, h) in haar_boxes:
            expand_w = int(w * 0.2)
            expand_h = int(h * 0.2)

            top = max(0, y - expand_h)
            right = min(w_img, x + w + expand_w)
            bottom = min(h_img, y + h + expand_h)
            left = max(0, x - expand_w)

            fr_boxes.append((top, right, bottom, left))

        if not fr_boxes:
            return []

        # Convert BGR → RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Extract face encodings
        encodings = face_recognition.face_encodings(rgb, known_face_locations=fr_boxes)

        # Nếu không encode được mặt nào → trả Unknown
        if len(encodings) == 0:
            return [(None, "Unknown")] * len(fr_boxes)

        results = []
        users = UserService(self.db)

        for encoding in encodings:
            user_id = None
            name = "Unknown"

            if self.known_encodings:
                distances = face_recognition.face_distance(self.known_encodings, encoding)
                best_idx = np.argmin(distances)
                best_dist = distances[best_idx]

                # --- FIXED: Tolerance = 0.6 (chuẩn face_recognition) ---
                if best_dist <= self.tolerance:
                    user_id = self.known_ids[best_idx]
                    name = users.get_user_name_by_id(user_id) or f"User {user_id}"

            results.append((user_id, name))

        return results


# ----------------------------------------------------
# Test lớp nhận diện (chỉ chạy khi file này chạy trực tiếp)
# ----------------------------------------------------
def main():
    from models.detector import FaceDetector
    db = DatabaseService()
    recognizer = FaceRecognizer(db)
    detector = FaceDetector()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Không mở được camera.")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        faces = detector.detect_faces(frame)
        results = recognizer.recognize(frame, faces)

        for (x, y, w, h), (uid, name) in zip(faces, results):
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)
            cv2.putText(frame, name, (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 0, 0), 2)

        cv2.imshow("Recognizer Test", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    db.close()


if __name__ == "__main__":
    main()

import cv2
import numpy as np

class FaceDetector:
    def __init__(self, cascade_path=None):
        path = cascade_path or cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.cascade = cv2.CascadeClassifier(path)

        if self.cascade.empty():
            raise ValueError(f"Không tải được file cascade: {path}")

    def detect_faces(self, frame, scale_factor=1.2, min_neighbors=5, min_size=(30,30)):

        # kiểm tra frame hợp lệ
        if frame is None or frame.size == 0:
            return []

        # đảm bảo 8bit
        if frame.dtype != "uint8":
            frame = frame.astype("uint8")

        # chuyển sang gray
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # detect
        faces = self.cascade.detectMultiScale(
            gray,
            scaleFactor=scale_factor,
            minNeighbors=min_neighbors,
            minSize=min_size
        )
        return faces


def main():
    detector = FaceDetector()
    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            continue

        frame = frame.astype("uint8")

        faces = detector.detect_faces(frame)

        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        cv2.imshow("Face Detector", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

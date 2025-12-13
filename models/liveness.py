import cv2
import dlib
from imutils import face_utils
from scipy.spatial import distance as dist
import os

class LivenessDetector:
    def __init__(self, shape_predictor_path, ear_threshold=0.25, consec_frames=2):

        if not os.path.exists(shape_predictor_path):
            raise FileNotFoundError(f"Không tìm thấy file landmark: {shape_predictor_path}")

        self.detector = dlib.get_frontal_face_detector()
        self.predictor = dlib.shape_predictor(shape_predictor_path)

        self.ear_threshold = ear_threshold
        self.consec_frames = consec_frames
        self.frame_counter = 0

    @staticmethod
    def eye_aspect_ratio(eye):
        A = dist.euclidean(eye[1], eye[5])
        B = dist.euclidean(eye[2], eye[4])
        C = dist.euclidean(eye[0], eye[3])
        return (A + B) / (2.0 * C)

    def is_blinking(self, gray):

        # nếu ảnh None hoặc không phải 2D → return False
        if gray is None or len(gray.shape) != 2:
            return False

        rects = self.detector(gray, 0)
        if len(rects) == 0:
            return False  # không có mặt → không xử lý

        for rect in rects:
            shape = self.predictor(gray, rect)
            shape = face_utils.shape_to_np(shape)

            # tách điểm mắt
            left_eye = shape[42:48]
            right_eye = shape[36:42]

            ear = (self.eye_aspect_ratio(left_eye) + self.eye_aspect_ratio(right_eye)) / 2.0

            if ear < self.ear_threshold:
                self.frame_counter += 1
                if self.frame_counter >= self.consec_frames:
                    self.frame_counter = 0
                    return True
            else:
                self.frame_counter = 0

        return False


def main():
    detector = LivenessDetector("shape_predictor_68_face_landmarks.dat")

    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        live = detector.is_blinking(gray)

        text = "Live (Blink)" if live else "Not Live"
        color = (0,255,0) if live else (0,0,255)

        cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, color, 2)
        cv2.imshow("Liveness", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

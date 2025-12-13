import cv2
import sys
from datetime import datetime
from tkinter import messagebox

from services.db_service import DatabaseService
from services.attendance_service import AttendanceService
from models.detector import FaceDetector
from models.recognizer import FaceRecognizer
from models.liveness import LivenessDetector
from services.user_service import UserService
from utils.config import *
import unicodedata
import os

db = DatabaseService()


# Hàm loại bỏ dấu để tránh lỗi file
def remove_accent(text):
    return ''.join(
        c for c in unicodedata.normalize('NFD', text)
        if unicodedata.category(c) != 'Mn'
    )


def main(name=None):
    # kiểm tra file landmark
    if not os.path.exists(LANDMARK_PATH):
        messagebox.showerror("Lỗi", f"Không tìm thấy file landmark:\n{LANDMARK_PATH}")
        return

    # kết nối DB
    attendance = AttendanceService(db, CSV_PATH)

    # load models
    detector = FaceDetector()
    recognizer = FaceRecognizer(db)
    liveness = LivenessDetector(LANDMARK_PATH)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Lỗi", "Không mở được camera.")
        sys.exit(1)

    messagebox.showinfo("Thông báo", "Nhấn 'q' để thoát điểm danh.")

    session_id = datetime.now().strftime("%Y%m%d%H%M")

    while True:
        ret, frame = cap.read()
        if not ret:
            messagebox.showerror("Lỗi", "Không đọc được frame từ camera!")
            break

        # detect faces
        faces = detector.detect_faces(frame)

        # liveness check (bảo vệ)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        try:
            is_live = liveness.is_blinking(gray)
        except:
            is_live = False

        # nhận diện
        results = recognizer.recognize(frame, faces)

        # tránh lỗi zip khi số lượng mismatch
        for idx in range(min(len(faces), len(results))):
            (x, y, w, h) = faces[idx]
            uid, name = results[idx]

            # khung màu xanh nếu real face
            color = (0, 255, 0) if is_live else (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)

            label = name if name else "Unknown"
            cv2.putText(frame, label, (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (0, 255, 0), 2)

            # nếu nhận diện được + liveness OK → log lại
            if uid is not None and is_live:
                attendance.log_attendance(uid, name, session_id)

        cv2.imshow("Face Attendance", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

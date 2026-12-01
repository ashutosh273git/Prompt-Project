import threading
import time
import cv2
import av
import mediapipe as mp
from streamlit_webrtc import VideoProcessorBase
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from modules.geometry import RIGHT_EYE, LEFT_EYE, ear, mar, head_pose
from modules.fatigue_engine import FatigueEngine

DEFAULT_CONFIG = {
    "ear_threshold": 0.22,
    "eye_close_seconds": 1.5,
    "mar_threshold": 0.60,
    "yawn_seconds": 1.0,
    "perclos_window": 60,
    "perclos_warning": 20,
    "pitch_threshold": 20,
    "alarm_enabled": True,
}

class DrowsinessVideoProcessor(VideoProcessorBase):
    def __init__(self):
        self.lock = threading.RLock()
        self.config = DEFAULT_CONFIG.copy()
        self.model_path = None
        self.landmarker = None
        self.engine = FatigueEngine()
        self.latest = {"status": "WAITING", "message": "Waiting for camera"}
        self.last_frame_time = time.monotonic()
        self.fps = 0.0
        self.frame_count = 0
        self._last_error = None

    def set_model_path(self, path):
        with self.lock:
            if self.model_path != path:
                self.model_path = path
                self._create_landmarker()

    def _create_landmarker(self):
        if not self.model_path:
            return
        options = vision.FaceLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=self.model_path),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            output_face_blendshapes=False,
            output_facial_transformation_matrixes=False,
        )
        self.landmarker = vision.FaceLandmarker.create_from_options(options)

    def update_config(self, config):
        with self.lock:
            self.config.update(config)

    def recv(self, frame):
        image = frame.to_ndarray(format="bgr24")
        height, width = image.shape[:2]
        now = time.monotonic()
        try:
            if self.landmarker is None:
                return av.VideoFrame.from_ndarray(image, format="bgr24")
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            result = self.landmarker.detect_for_video(mp_image, int(now * 1000))

            with self.lock:
                config = self.config.copy()

            if result.face_landmarks:
                landmarks = result.face_landmarks[0]
                ear_left = ear(landmarks, LEFT_EYE, width, height)
                ear_right = ear(landmarks, RIGHT_EYE, width, height)
                ear_value = (ear_left + ear_right) / 2.0
                mar_value = mar(landmarks, width, height)
                pitch, yaw, roll = head_pose(landmarks, width, height)
                metrics = self.engine.update(now, ear_value, mar_value, pitch, config)
                metrics.update({
                    "yaw": yaw, "roll": roll, "face_detected": True,
                    "message": metrics["message"],
                })
                self._draw_landmarks(image, landmarks, width, height)
                self._draw_overlay(image, metrics)
                with self.lock:
                    self.latest = metrics
            else:
                with self.lock:
                    self.latest = {
                        "status": "NO FACE", "message": "Face not detected. Center your face in the camera.",
                        "face_detected": False, "ear": 0.0, "mar": 0.0,
                        "perclos": 0.0, "score": 0, "pitch": 0.0,
                    }
                cv2.putText(image, "FACE NOT DETECTED", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)

            elapsed = max(now - self.last_frame_time, 1e-6)
            instant_fps = 1.0 / elapsed
            self.fps = instant_fps if self.fps == 0 else 0.85 * self.fps + 0.15 * instant_fps
            self.last_frame_time = now
            cv2.putText(image, f"FPS: {self.fps:.1f}", (width - 150, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        except Exception as exc:
            self._last_error = str(exc)
            cv2.putText(image, "PROCESSING ERROR - check app logs", (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)

        return av.VideoFrame.from_ndarray(image, format="bgr24")

    def _draw_landmarks(self, image, landmarks, width, height):
        # Draw eye and mouth points, not every mesh point, to keep the preview readable.
        for idx in RIGHT_EYE + LEFT_EYE:
            p = (int(landmarks[idx].x * width), int(landmarks[idx].y * height))
            cv2.circle(image, p, 2, (0, 255, 180), -1)
        for idx in [13, 14, 78, 308]:
            p = (int(landmarks[idx].x * width), int(landmarks[idx].y * height))
            cv2.circle(image, p, 3, (255, 180, 0), -1)

    def _draw_overlay(self, image, metrics):
        color = (0, 200, 0) if metrics["status"] == "SAFE" else (0, 165, 255)
        if metrics["status"] == "DROWSY":
            color = (0, 0, 255)
        cv2.rectangle(image, (10, 10), (300, 112), (20, 20, 20), -1)
        cv2.putText(image, metrics["status"], (20, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        cv2.putText(image, f'EAR {metrics["ear"]:.3f}  MAR {metrics["mar"]:.3f}', (20, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
        cv2.putText(image, f'PERCLOS {metrics["perclos"]:.1f}%  SCORE {metrics["score"]}', (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255,255,255), 1)

    def snapshot(self):
        with self.lock:
            snap = self.engine.snapshot(self.latest.copy())
            snap["fps"] = self.fps
            snap["error"] = self._last_error
            return snap

import math
import numpy as np

# MediaPipe Face Landmarker / Face Mesh landmark indices.
RIGHT_EYE = [33, 160, 158, 133, 153, 144]
LEFT_EYE  = [362, 385, 387, 263, 373, 380]
MOUTH_VERTICAL = [13, 14]
MOUTH_HORIZONTAL = [78, 308]

def _distance(a, b):
    return math.dist(a, b)

def ear(landmarks, indices, width, height):
    pts = [(landmarks[i].x * width, landmarks[i].y * height) for i in indices]
    p1, p2, p3, p4, p5, p6 = pts
    horizontal = _distance(p1, p4)
    if horizontal < 1e-6:
        return 0.0
    return (_distance(p2, p6) + _distance(p3, p5)) / (2.0 * horizontal)

def mar(landmarks, width, height):
    top = landmarks[MOUTH_VERTICAL[0]]
    bottom = landmarks[MOUTH_VERTICAL[1]]
    left = landmarks[MOUTH_HORIZONTAL[0]]
    right = landmarks[MOUTH_HORIZONTAL[1]]
    p_top = (top.x * width, top.y * height)
    p_bottom = (bottom.x * width, bottom.y * height)
    p_left = (left.x * width, left.y * height)
    p_right = (right.x * width, right.y * height)
    horizontal = _distance(p_left, p_right)
    return _distance(p_top, p_bottom) / max(horizontal, 1e-6)

def head_pose(landmarks, width, height):
    """Return approximate pitch/yaw/roll in degrees using solvePnP."""
    import cv2
    image_points = np.array([
        [landmarks[1].x * width, landmarks[1].y * height],       # nose
        [landmarks[152].x * width, landmarks[152].y * height],   # chin
        [landmarks[33].x * width, landmarks[33].y * height],    # eye corner
        [landmarks[263].x * width, landmarks[263].y * height],  # eye corner
        [landmarks[61].x * width, landmarks[61].y * height],    # mouth
        [landmarks[291].x * width, landmarks[291].y * height],  # mouth
    ], dtype=np.float64)
    model_points = np.array([
        (0.0, 0.0, 0.0),
        (0.0, -63.6, -12.5),
        (-43.3, 32.7, -26.0),
        (43.3, 32.7, -26.0),
        (-28.9, -28.9, -24.1),
        (28.9, -28.9, -24.1),
    ], dtype=np.float64)
    focal = float(width)
    camera = np.array([[focal, 0, width / 2], [0, focal, height / 2], [0, 0, 1]], dtype=np.float64)
    distortion = np.zeros((4, 1), dtype=np.float64)
    ok, rotation, _ = cv2.solvePnP(model_points, image_points, camera, distortion, flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        return 0.0, 0.0, 0.0
    matrix, _ = cv2.Rodrigues(rotation)
    angles = cv2.RQDecomp3x3(matrix)[0]
    pitch, yaw, roll = [float(v) for v in angles]
    return pitch, yaw, roll

from pathlib import Path
from urllib.request import urlretrieve

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)

def ensure_model() -> Path:
    """Download Google's pretrained Face Landmarker asset once; no training occurs."""
    project_root = Path(__file__).resolve().parents[1]
    model_dir = project_root / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / "face_landmarker.task"
    if model_path.exists() and model_path.stat().st_size > 1_000_000:
        return model_path

    temp_path = model_dir / "face_landmarker.task.part"
    try:
        urlretrieve(MODEL_URL, temp_path)
        if temp_path.stat().st_size < 1_000_000:
            raise RuntimeError("Downloaded model file is unexpectedly small.")
        temp_path.replace(model_path)
    except Exception:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)
        raise
    return model_path

# Driver Drowsiness Monitor

A Streamlit-based educational prototype for live driver-fatigue indicator monitoring. It uses Google's **pretrained MediaPipe Face Landmarker** (downloaded automatically on first run), OpenCV geometry, and transparent rule-based heuristics. **No custom model training or dataset is required.**

## Features

- Live browser camera through `streamlit-webrtc`
- Face landmarks, eye and mouth landmark overlays
- Eye Aspect Ratio (EAR), blink counting and prolonged eye closure
- Mouth Aspect Ratio (MAR) and sustained-yawn counting
- Rolling-window PERCLOS estimate
- Approximate head pose (pitch/yaw/roll) with OpenCV `solvePnP`
- Rule-based SAFE / WARNING / DROWSY states and score
- Live metrics, charts, event log, browser audio alarm and CSV downloads
- Adjustable thresholds and in-memory video processing

## Requirements

- Python 3.10 or 3.11 recommended
- Webcam and a modern browser
- Internet access on first launch to download the MediaPipe `.task` asset

Python 3.12 may work depending on the wheels available for the pinned dependency versions. If installation fails, use Python 3.11.

## Run locally (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Open the local URL printed by Streamlit and allow camera access.

## Deploy to Streamlit Community Cloud

1. Push this project to a GitHub repository.
2. Open https://share.streamlit.io/ and connect the repository.
3. Set the main file path to `app.py`.
4. Deploy. The MediaPipe task asset downloads automatically at startup.
5. Open the app over HTTPS and grant camera permission.

### WebRTC connectivity

The app includes Google's public STUN server. Some restrictive networks require TURN relay configuration. For reliable use across different networks, configure a TURN service and add its ICE server credentials through Streamlit secrets. Never commit TURN credentials to GitHub.

Example shape for a private `.streamlit/secrets.toml` (do not publish real credentials):

```toml
[webrtc]
turn_url = "turn:your-turn-server:3478"
turn_username = "your-username"
turn_credential = "your-password"
```

The current starter uses STUN only; TURN integration can be added for networks where direct peer connectivity fails.

## How the indicators work

- **EAR:** ratio of vertical to horizontal eye landmark distances. A low value can indicate eye closure.
- **MAR:** mouth opening relative to mouth width. Sustained opening is counted as a possible yawn.
- **PERCLOS approximation:** percentage of sampled frames in the rolling window classified as closed-eye frames. It is frame-sampled, not a validated clinical PERCLOS measurement.
- **Head pose:** approximate Euler angles from six facial landmarks and a generic 3D face model.
- **Score/status:** transparent heuristic rules. Thresholds are configurable and should be calibrated for the camera, face, and environment.

## Limitations and safety

This is an educational prototype, **not a certified driver-safety system** and not a medical device. It can produce false positives and false negatives. Glasses, sunlight, darkness, camera angle, occlusion, facial variation, and low frame rate can affect results. The generic head-pose model and threshold rules need validation before any real-world use. Never rely on this application to decide whether it is safe to drive. If sleepy, stop somewhere safe and rest.

Video frames are processed in memory and are not intentionally recorded. Metrics/events are held in the active app session; downloadable CSVs are provided. Streamlit Community Cloud is not a guaranteed persistent database.

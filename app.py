import streamlit as st
import pandas as pd
import plotly.express as px
from streamlit_webrtc import webrtc_streamer, WebRtcMode, RTCConfiguration
from modules.video_processor import DrowsinessVideoProcessor
from modules.model_asset import ensure_model
from modules.session_store import SessionStore
from dashboard.styles import apply_styles
from dashboard.components import render_metric_cards, render_status

st.set_page_config(page_title="Driver Drowsiness Monitor", page_icon="🚗", layout="wide")
apply_styles()

@st.cache_resource
def get_session_store():
    return SessionStore()

@st.cache_resource
def model_ready():
    return ensure_model()

store = get_session_store()

st.markdown("""
<div class="hero">
  <div class="eyebrow">COMPUTER VISION · REAL-TIME MONITORING</div>
  <h1>Driver Drowsiness Monitor</h1>
  <p>Live fatigue indicators using pretrained facial landmarks and transparent rule-based logic.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Monitoring settings")
    st.caption("Starting thresholds are illustrative. Calibrate them for your camera and lighting.")
    ear_threshold = st.slider("EAR closure threshold", 0.10, 0.35, 0.22, 0.01)
    eye_close_seconds = st.slider("Prolonged eye closure (seconds)", 0.5, 3.0, 1.5, 0.1)
    mar_threshold = st.slider("MAR yawn threshold", 0.20, 1.00, 0.60, 0.05)
    yawn_seconds = st.slider("Minimum yawn duration (seconds)", 0.5, 3.0, 1.0, 0.1)
    perclos_window = st.slider("PERCLOS window (seconds)", 15, 120, 60, 5)
    perclos_warning = st.slider("PERCLOS warning threshold (%)", 5, 50, 20, 1)
    pitch_threshold = st.slider("Downward head pitch threshold (degrees)", 5, 45, 20, 1)
    alarm_enabled = st.toggle("Enable browser alarm", value=True)
    st.divider()
    st.caption("Camera frames are processed in memory and are not recorded or uploaded as saved video.")

try:
    model_path = model_ready()
except Exception as exc:
    st.error(f"Could not prepare the MediaPipe model: {exc}")
    st.info("Check your internet connection. The model asset is downloaded automatically on first run.")
    st.stop()

# A unique processor context per browser session.
if "processor" not in st.session_state:
    st.session_state.processor = DrowsinessVideoProcessor()
processor = st.session_state.processor
processor.update_config({
    "ear_threshold": ear_threshold,
    "eye_close_seconds": eye_close_seconds,
    "mar_threshold": mar_threshold,
    "yawn_seconds": yawn_seconds,
    "perclos_window": perclos_window,
    "perclos_warning": perclos_warning,
    "pitch_threshold": pitch_threshold,
    "alarm_enabled": alarm_enabled,
})
processor.set_model_path(str(model_path))

st.markdown("### Live monitoring")
st.caption("Allow camera access when your browser asks. Keep your face centered and ensure the eyes and mouth are visible.")

rtc_config = RTCConfiguration({
    "iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]
})
ctx = webrtc_streamer(
    key=f"drowsiness-{id(processor)}",
    mode=WebRtcMode.SENDRECV,
    rtc_configuration=rtc_config,
    media_stream_constraints={"video": True, "audio": False},
    video_processor_factory=lambda: processor,
    async_processing=True,
)

if not ctx.state.playing:
    st.info("Press **START** in the camera panel to begin live monitoring.")

# Metrics and charts refresh independently while the WebRTC stream is active.
@st.fragment(run_every="1s")
def live_panel():
    snapshot = processor.snapshot()
    status = snapshot.get("status", "WAITING")
    render_status(status, snapshot.get("message", "Waiting for camera"))
    render_metric_cards(snapshot)

    # Play one short browser-side alarm tone for each newly registered drowsiness alert.
    if alarm_enabled and status == "DROWSY":
        previous_alert = st.session_state.get("last_played_alert_count", 0)
        current_alert = snapshot.get("alert_count", 0)
        if current_alert > previous_alert:
            st.audio("assets/alarm.wav", format="audio/wav", autoplay=True)
            st.session_state.last_played_alert_count = current_alert

    left, right = st.columns([1.4, 1])
    with left:
        st.markdown("#### Live indicators")
        history = snapshot.get("history", [])
        if history:
            df = pd.DataFrame(history)
            if not df.empty and "elapsed" in df:
                fig = px.line(df, x="elapsed", y=["ear", "mar"], labels={
                    "elapsed": "Session time (seconds)", "value": "Ratio", "variable": "Indicator"
                })
                fig.update_layout(height=300, margin=dict(l=10, r=10, t=20, b=10), legend_title="")
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("Indicator charts will appear after the camera starts.")
    with right:
        st.markdown("#### Session summary")
        st.metric("Blink count", snapshot.get("blink_count", 0))
        st.metric("Yawns detected", snapshot.get("yawn_count", 0))
        st.metric("Drowsy alerts", snapshot.get("alert_count", 0))
        st.metric("Drowsy time", f'{snapshot.get("drowsy_seconds", 0):.1f} s')
        st.metric("Head pitch", f'{snapshot.get("pitch", 0):.1f}°')

    st.markdown("#### Recent events")
    events = snapshot.get("events", [])
    if events:
        st.dataframe(pd.DataFrame(events[-10:][::-1]), use_container_width=True, hide_index=True)
    else:
        st.caption("No events recorded yet.")

    report = snapshot.get("history", [])
    if report:
        csv = pd.DataFrame(report).to_csv(index=False).encode("utf-8")
        st.download_button("Download indicator data (CSV)", csv, "drowsiness_session.csv", "text/csv")
    event_csv = pd.DataFrame(events).to_csv(index=False).encode("utf-8") if events else b""
    if events:
        st.download_button("Download event log (CSV)", event_csv, "drowsiness_events.csv", "text/csv")

live_panel()

st.markdown("""
<div class="footnote">
<strong>Important:</strong> This is an educational prototype, not a certified driver-safety device.
It can miss fatigue or produce false alarms. Never use it as a substitute for rest, safe driving
practices, or validated in-vehicle safety equipment.
</div>
""", unsafe_allow_html=True)

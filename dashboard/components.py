import streamlit as st

def render_status(status, message):
    colors = {"SAFE": "#16a36a", "WARNING": "#d69b27", "DROWSY": "#dc4545",
              "NO FACE": "#d69b27", "WAITING": "#64748b"}
    color = colors.get(status, "#64748b")
    st.markdown(
        f'<div class="status-card" style="border-left:5px solid {color}">'
        f'<h3>{status}</h3><p>{message}</p></div>',
        unsafe_allow_html=True
    )

def render_metric_cards(data):
    cols = st.columns(5)
    items = [
        ("EAR", f'{data.get("ear", 0):.3f}'),
        ("MAR", f'{data.get("mar", 0):.3f}'),
        ("PERCLOS", f'{data.get("perclos", 0):.1f}%'),
        ("Drowsiness score", f'{data.get("score", 0)}/100'),
        ("FPS", f'{data.get("fps", 0):.1f}'),
    ]
    for col, (label, value) in zip(cols, items):
        col.metric(label, value)

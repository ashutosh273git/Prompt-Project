import streamlit as st

def apply_styles():
    st.markdown("""
    <style>
    .stApp { background: #0b1020; color: #e8edf7; }
    [data-testid="stSidebar"] { background: #111a2d; }
    .hero { padding: 1.3rem 1.5rem; border: 1px solid #263653; border-radius: 18px;
            background: linear-gradient(120deg,#14233d,#111827); margin-bottom: 1.3rem; }
    .hero h1 { margin: .25rem 0; font-size: 2.25rem; color: #f5f8ff; }
    .hero p { color: #a8b6cc; margin: 0; }
    .eyebrow { color: #64d8c4; font-size: .72rem; letter-spacing: .16em; font-weight: 700; }
    .status-card { border: 1px solid #263653; border-radius: 14px; padding: 1rem 1.2rem;
                   background: #111a2d; margin: .5rem 0 1rem 0; }
    .status-card h3 { margin: 0; font-size: 1.25rem; }
    .status-card p { color: #a8b6cc; margin: .35rem 0 0 0; }
    .footnote { margin-top: 2rem; padding: 1rem; border: 1px solid #5a4825;
                border-radius: 12px; background: #211c13; color: #e8d9b8; font-size: .85rem; }
    div[data-testid="stMetric"] { background: #111a2d; border: 1px solid #263653;
      padding: 12px; border-radius: 12px; }
    </style>
    """, unsafe_allow_html=True)

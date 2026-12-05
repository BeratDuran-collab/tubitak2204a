from __future__ import annotations
import streamlit as st

PROJECT_TITLE = "Spektral Nabız"
PROJECT_TAG = "TÜBİTAK 2204-A"
PROJECT_ONE_LINE_DESC = "Görsel uyaranlara verilen fizyolojik EKG tepkilerini inceleyen araştırma prototipi."
FIREBASE_DB_URL = "https://spektral-nabiz-default-rtdb.europe-west1.firebasedatabase.app"
DEFAULT_GROUP_ID = "grup1"
STALE_DATA_SECONDS = 15
ELEVENLABS_VOICE_ID = "WxzalgG0j2cVO7dNY5bfs"

def secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
        return str(value) if value is not None else default
    except Exception:
        return default

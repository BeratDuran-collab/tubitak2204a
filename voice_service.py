from __future__ import annotations
import requests
from config import secret, ELEVENLABS_VOICE_ID

def synthesize_turkish(text: str) -> bytes:
    api_key = secret("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ElevenLabs anahtarı tanımlı değil. ELEVENLABS_API_KEY değerini Streamlit Secrets'e ekleyin.")
    voice_id = secret("ELEVENLABS_VOICE_ID", ELEVENLABS_VOICE_ID)
    response = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
        json={"text": text, "model_id": "eleven_multilingual_v2",
              "voice_settings": {"stability": 0.48, "similarity_boost": 0.82,
                                 "style": 0.25, "use_speaker_boost": True}},
        timeout=35
    )
    if not response.ok:
        try: detail = response.json().get("detail", {}).get("message", response.text[:180])
        except Exception: detail = response.text[:180]
        raise RuntimeError(f"ElevenLabs yanıtı: {detail}")
    return response.content

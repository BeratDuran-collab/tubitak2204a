from __future__ import annotations
import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path
from voice_service import synthesize_turkish

_component = components.declare_component("spektral_zeta",
    path=str(Path(__file__).parent / "zeta_component"))

COMMANDS = {
    "test_on": ("test_on", "Mevcut test sinyalini başlatıyorum."),
    "test_off": ("test_off", "Test sinyalini durduruyorum."),
    "analyze": ("analyze", "Veriyi analiz ediyorum."),
    "history": ("history", "Geçmiş raporlarını açıyorum."),
    "next_subject": ("next_subject", "Denek kaydını kontrol edip sonraki deneğe geçiyorum."),
    "help": ("help", "Şu anda test sinyalini başlatabilir veya durdurabilir, veriyi analiz edebilir ve geçmiş raporlarını açabilirim.")
}

def interpret_command(command: str):
    text = " ".join(command.lower().translate(str.maketrans({"ı":"i","ş":"s","ğ":"g","ü":"u","ö":"o","ç":"c"})).split())
    if any(x in text for x in ("test sinyalini durdur", "test modunu kapat", "testi durdur", "test sinyalini kapat")):
        return COMMANDS["test_off"]
    if any(x in text for x in ("test sinyalini", "test modunu", "test sinyali modu")) and any(x in text for x in ("ac", "baslat", "aktiflestir", "etkinlestir")):
        return COMMANDS["test_on"]
    if any(x in text for x in ("analiz et", "veriyi analiz", "ekg yi analiz")):
        return COMMANDS["analyze"]
    if any(x in text for x in ("gecmisi ac", "raporlari ac", "gecmis rapor")):
        return COMMANDS["history"]
    if "denek" in text and any(x in text for x in ("sonraki", "bitir", "tamamla")):
        return COMMANDS["next_subject"]
    if any(x in text for x in ("ne yapabilirsin", "yardim", "komutlar")):
        return COMMANDS["help"]
    return ("unknown", "Bu komutu henüz tanımıyorum. Yardım isteyebilirsin.")

def render_zeta():
    event = _component(key="zeta_component", default=None)
    if isinstance(event, dict):
        kind = event.get("type")
        if kind == "command" and event.get("command") and event.get("event_id") != st.session_state.get("zeta_last_event"):
            st.session_state.zeta_last_event = event.get("event_id")
            action, reply = interpret_command(event["command"])
            st.session_state.zeta_action = action
            st.session_state.zeta_last_reply = reply
            try:
                st.session_state.zeta_reply_audio = synthesize_turkish(reply)
                st.session_state.zeta_voice_error = ""
            except Exception as exc:
                st.session_state.zeta_voice_error = str(exc)
            st.rerun()
        elif kind == "status":
            st.session_state.zeta_mic_status = event.get("status", "")
    st.markdown("### Z E T A  ·  VOICE INTERFACE")
    st.caption("Mikrofonu etkinleştir; iki alkıştan sonra “Zeta” ve komutunu söyle. İstersen aşağıdaki komut alanını da kullanabilirsin.")
    if st.session_state.get("zeta_last_reply"):
        st.info(st.session_state.zeta_last_reply)
    if st.session_state.get("zeta_voice_error"):
        st.caption("ElevenLabs seslendirmesi kullanılamadı: " + st.session_state.zeta_voice_error)
    audio = st.session_state.get("zeta_reply_audio")
    if audio:
        st.audio(audio, format="audio/mpeg", autoplay=True)
    with st.expander("Komutu yazıyla gönder"):
        command = st.text_input("Zeta komutu", key="zeta_text_command")
        if st.button("Komutu çalıştır", key="zeta_text_submit"):
            action, reply = interpret_command(command)
            st.session_state.zeta_action = action
            st.session_state.zeta_last_reply = reply
            try:
                st.session_state.zeta_reply_audio = synthesize_turkish(reply)
            except Exception as exc:
                st.session_state.zeta_voice_error = str(exc)
            st.rerun()

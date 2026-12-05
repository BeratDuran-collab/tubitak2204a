from __future__ import annotations
import os, time, hashlib
from datetime import datetime
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config import PROJECT_TITLE, PROJECT_TAG, PROJECT_ONE_LINE_DESC, DEFAULT_GROUP_ID, STALE_DATA_SECONDS
from auth import render_auth_gate, logout
from database import fetch_group_data, load_subject_records, save_subject_records
from ecg_processing import parse_samples, moving_average, analyze_ecg_signal
from subject_manager import complete_subject_measurement, reset_subjects
from file_analysis import render_file_analysis
from zeta_assistant import render_zeta
from styles import apply_theme

st.set_page_config(page_title=f"{PROJECT_TITLE} | {PROJECT_TAG}", page_icon="assets/logo.png", layout="wide")
apply_theme()

if not render_auth_gate():
    st.stop()

user = st.session_state.auth_user
uid = user["uid"]
st.session_state.setdefault("group_id", DEFAULT_GROUP_ID)
st.session_state.setdefault("active_page", "Analiz")
st.session_state.setdefault("auto_sync", False)
st.session_state.setdefault("poll_interval", 2)
st.session_state.setdefault("smooth_stream", True)
st.session_state.setdefault("test_mode", False)
st.session_state.setdefault("stream_window_samples", 1000)
st.session_state.setdefault("stream_buffer", [])
st.session_state.setdefault("last_seq_seen", None)
st.session_state.setdefault("last_packet_hash", None)
st.session_state.setdefault("last_payload", None)
st.session_state.setdefault("subject_index", 1)
if "subject_records" not in st.session_state:
    try:
        st.session_state.subject_records = load_subject_records(uid, st.session_state.auth_token)
    except Exception:
        st.session_state.subject_records = []

with st.sidebar:
    st.image("assets/logo.png", width=74)
    st.markdown("## SPEKTRAL NABIZ")
    st.caption(user.get("email", "Kullanıcı"))
    st.divider()
    pages = ["Analiz", "Geçmiş / Raporlar", "Dosyadan EKG Analizi",
             "Donanım & Ön İşleme", "Frekans Rehberi", "Proje & Bilimsel Notlar"]
    st.session_state.active_page = st.radio("Bölümler", pages,
        index=pages.index(st.session_state.active_page) if st.session_state.active_page in pages else 0)
    st.divider()
    st.session_state.auto_sync = st.toggle("Canlı akışı otomatik yenile", value=st.session_state.auto_sync)
    st.session_state.poll_interval = st.slider("Yenileme aralığı (sn)", 1, 10, int(st.session_state.poll_interval))
    if st.button("Oturumu kapat", use_container_width=True):
        logout()
        st.rerun()

st.markdown(f"""
<div class="sn-banner">
 <h1 class="sn-title">{PROJECT_TITLE}</h1>
 <p class="sn-desc">{PROJECT_ONE_LINE_DESC}</p>
 <strong style="color:#c7cbd1;letter-spacing:.22em">{PROJECT_TAG}</strong>
</div>""", unsafe_allow_html=True)

profile_col, account_col = st.columns([5, 1])
with account_col:
    with st.popover("◉ " + (user.get("name") or user.get("email", "Profil")), use_container_width=True):
        st.write("**Hesap bilgileri**")
        st.caption(user.get("email", ""))
        st.text_input("Görünen ad", key="profile_display_name",
                      value=user.get("name", "") if "profile_display_name" not in st.session_state else st.session_state.profile_display_name)
        avatar = st.file_uploader("Profil fotoğrafı (bu oturum)", type=["png", "jpg", "jpeg"], key="profile_avatar")
        if avatar:
            st.image(avatar, width=90)
        st.caption("Profil fotoğrafı ve görünen ad şu sürümde yalnızca oturum arayüzünde tutulur.")
page = st.session_state.active_page

if page == "Analiz":
    render_zeta()
    zeta_action = st.session_state.pop("zeta_action", None)
    finish_requested = zeta_action == "next_subject"
    if zeta_action == "test_on":
        st.session_state.test_mode = True
        st.session_state.connection_status = "Dahili test sinyali etkin"
    elif zeta_action == "test_off":
        st.session_state.test_mode = False
        st.session_state.stream_buffer = []
        st.session_state.connection_status = "Test sinyali durduruldu"
    elif zeta_action == "history":
        st.session_state.active_page = "Geçmiş / Raporlar"
        st.rerun()
    elif zeta_action == "analyze":
        st.session_state.zeta_last_reply = "Analiz, mevcut EKG örnekleri üzerinden aşağıda görüntüleniyor."
    elif zeta_action == "help":
        st.session_state.zeta_last_reply = "Test sinyalini başlat/durdur, EKG verisini analiz et veya geçmiş raporlarını aç komutlarını kullanabilirsin."
    st.divider()
    left, right = st.columns([1, 2])
    with left:
        st.subheader("Denek akışı ve bağlantı")
        group_id = st.text_input("Grup kimliği", value=st.session_state.group_id)
        st.session_state.group_id = "".join(c for c in group_id.lower().strip() if c.isalnum() or c in "_-") or DEFAULT_GROUP_ID
        stimulus = st.selectbox("Deney aşaması", [
            "Dinlenme (Baseline)", "Görsel Uyaran — Sakin Doğa",
            "Görsel Uyaran — Odak / Görev", "Görsel Uyaran — Yüksek Tempo"
        ])
        fs_in = st.number_input("Örnekleme frekansı (Hz)", 20.0, 2000.0,
                                float((st.session_state.last_payload or {}).get("fs", 100.0)), 1.0)
        st.session_state.smooth_stream = st.toggle("Hafif yumuşatma", value=st.session_state.smooth_stream)
        test_mode = st.toggle("Mevcut test sinyali modu", key="test_mode",
                              help="Dahili sentetik EKG sinyali; gerçek sensör verisi değildir.")
        manual = st.button("Veriyi şimdi çek", type="primary", use_container_width=True)
        if manual or st.session_state.auto_sync or test_mode:
            if test_mode:
                t = np.arange(0, 8, 1/fs_in)
                phase = (t * 1.2) % 1.0
                signal = 2048 + 700*(0.15*np.exp(-((phase-.18)/.035)**2)
                    -.22*np.exp(-((phase-.28)/.012)**2)
                    +1.35*np.exp(-((phase-.30)/.015)**2)
                    -.30*np.exp(-((phase-.32)/.012)**2)
                    +.32*np.exp(-((phase-.52)/.055)**2))
                st.session_state.stream_buffer = signal.tolist()
                st.session_state.last_payload = {"fs": fs_in, "source": "test_mode"}
                st.session_state.connection_status = "Dahili test sinyali"
            else:
                packet, status, live = fetch_group_data(st.session_state.group_id, uid, st.session_state.auth_token)
                if live and packet:
                    st.session_state.last_payload = packet
                    arr = parse_samples(packet.get("samples"))
                    seq = packet.get("seq", packet.get("timestamp"))
                    if seq is None or seq != st.session_state.last_seq_seen:
                        st.session_state.stream_buffer = (st.session_state.stream_buffer + arr.tolist())[-int(st.session_state.stream_window_samples):]
                        st.session_state.last_seq_seen = seq
                    st.session_state.connection_status = status
                    st.session_state.last_fetch_epoch = time.time()
                else:
                    st.session_state.connection_status = status
        st.caption(f"Bağlantı: {st.session_state.get('connection_status', 'Bekleniyor')}")
        if st.session_state.get("last_fetch_epoch"):
            age = int(time.time() - st.session_state.last_fetch_epoch)
            if age > STALE_DATA_SECONDS:
                st.warning(f"Son canlı veri {age} saniye önce alındı.")
    samples_raw = np.asarray(st.session_state.stream_buffer, dtype=float)
    samples = moving_average(samples_raw, fs_in, st.session_state.smooth_stream)
    metrics = analyze_ecg_signal(samples, fs_in)
    if finish_requested:
        if metrics.get("is_valid"):
            complete_subject_measurement(st.session_state.subject_index, metrics, stimulus)
            try:
                save_subject_records(uid, st.session_state.subject_records, st.session_state.auth_token)
                st.session_state.zeta_last_reply = "Denek kaydı başarıyla kaydedildi."
            except Exception as exc:
                st.session_state.zeta_last_reply = f"Denek kaydı oluşturuldu ancak buluta kaydedilemedi: {exc}"
        else:
            st.session_state.zeta_last_reply = "Ölçüm geçerli olmadığı için denek kaydedilmedi. Önce yeterli EKG verisi alınmalı."
        st.rerun()
    with right:
        st.subheader(f"Canlı EKG — Denek {st.session_state.subject_index}")
        if samples.size:
            fig = go.Figure(go.Scatter(x=np.arange(len(samples))/fs_in, y=samples, mode="lines",
                                       line={"color":"#cbd0d8","width":1.6}))
            fig.update_layout(height=330, margin=dict(l=10,r=10,t=20,b=10),
                              paper_bgcolor="#090a0c",plot_bgcolor="#111317",
                              font_color="#e5e7eb",xaxis_title="Zaman (s)",yaxis_title="ADC / genlik")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Henüz EKG örneği yok. ESP32 verisi gönderin veya mevcut test sinyali modunu açın.")
        if metrics["is_valid"]:
            a,b,c = st.columns(3)
            a.metric("BPM", f'{metrics["bpm"]:.1f}')
            b.metric("SDNN", f'{metrics["sdnn_ms"]:.1f} ms' if metrics["sdnn_ms"] is not None else "Raporlanmadı")
            c.metric("RMSSD", f'{metrics["rmssd_ms"]:.1f} ms' if metrics["rmssd_ms"] is not None else "Raporlanmadı")
            if not metrics.get("hrv_valid", False):
                st.info("Ritim hızı tahmin edildi; kayıt süresi/kalitesi HRV (SDNN ve RMSSD) için yeterli değil.")
            if metrics.get("hrv_valid", False):
                st.success(metrics["quality"])
            else:
                st.info(metrics["quality"])
        else:
            st.warning(f'Geçersiz ölçüm: {metrics["quality"]}')
        st.caption(metrics["measurement_note"])
        if st.button(f"Denek {st.session_state.subject_index}'i bitir ve sonraki deneğe geç",
                     disabled=samples.size == 0, type="primary"):
            record = complete_subject_measurement(st.session_state.subject_index, metrics, stimulus)
            try:
                save_subject_records(uid, st.session_state.subject_records, st.session_state.auth_token)
                st.success("Denek kaydı kullanıcı hesabına kaydedildi.")
            except Exception as exc:
                st.error(f"Kayıt yalnızca bu oturumda tutuldu; veritabanına yazılamadı: {exc}")
            st.rerun()
    if st.session_state.auto_sync:
        time.sleep(int(st.session_state.poll_interval))
        st.rerun()

elif page == "Geçmiş / Raporlar":
    st.subheader("Denek bazlı geçmiş raporlar")
    records = st.session_state.subject_records
    if records:
        df = pd.DataFrame(records)
        st.dataframe(df, use_container_width=True)
        st.download_button("CSV raporunu indir", df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="spektral_nabiz_rapor.csv", mime="text/csv")
        if st.button("Tüm denek kayıtlarını sıfırla"):
            reset_subjects()
            try: save_subject_records(uid, [], st.session_state.auth_token)
            except Exception as exc: st.error(f"Bulut kaydı temizlenemedi: {exc}")
            st.rerun()
    else:
        st.info("Henüz denek kaydı yok.")

elif page == "Dosyadan EKG Analizi":
    render_file_analysis()

elif page == "Donanım & Ön İşleme":
    st.subheader("ESP32, EKG sensörü ve veri hattı")
    st.markdown("""
    ESP32 örnekleri Firebase Realtime Database'e aktarır. Uygulama `samples`, `fs`,
    `seq` ve `timestamp` alanlarını okur. Analizden önce örnek sayısı, ADC doygunluğu,
    sinyal değişkenliği ve R tepesi/RR aralıkları kontrol edilir.

    **Önemli:** Bu sürüm mevcut ortak `/gruplar/{group_id}` ESP32 yolunu geriye dönük
    uyumluluk için okur. Bu yolun herkesçe okunmasını önlemek için Firebase kurallarını
    ve cihaz yazma kimlik doğrulamasını ayrıca yapılandırın.
    """)

elif page == "Frekans Rehberi":
    st.subheader("Deneysel ses uyaranları")
    st.warning("Frekansların belirli duyguları tedavi ettiği veya fizyolojik sonuçları garanti ettiği bilimsel olarak kabul edilmiş değildir.")
    for hz, desc in [(174,"Düşük frekanslı deneysel uyaran"),(396,"Deneysel ses uyaranı"),
                     (432,"Deneysel ses uyaranı"),(528,"Deneysel ses uyaranı"),
                     (639,"Deneysel ses uyaranı"),(741,"Yüksek frekanslı deneysel uyaran")]:
        st.write(f"**{hz} Hz:** {desc}")

elif page == "Proje & Bilimsel Notlar":
    st.subheader("Bilimsel yöntem ve sınırlılıklar")
    st.markdown("""
    - EKG, kalbin elektriksel aktivitesini ölçer; tek başına öznel duygu durumunu belirleyemez.
    - BPM ve HRV ölçümleri kayıt süresi, örnekleme frekansı, hareket artefaktı, elektrot teması ve algoritma doğruluğundan etkilenir.
    - Kısa kayıtlar için SDNN/RMSSD sunulmaması, ölçümün olduğundan güvenilir gösterilmesini önler.
    - Otomatik R tepesi bulma yöntemi bu prototipte klinik olarak doğrulanmış değildir; referans EKG ve uzman değerlendirmesiyle doğrulanmalıdır.
    - Katılımcılardan bilgilendirilmiş onam alınmalı; kimlik bilgileri yerine kodlanmış denek numaraları kullanılmalıdır.
    """)
st.divider()
st.caption("Spektral Nabız — araştırma ve eğitim prototipi. Tıbbi tanı, teşhis veya tedavi amacı taşımaz.")

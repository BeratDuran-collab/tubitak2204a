from __future__ import annotations
import base64, hashlib, secrets, urllib.parse
import requests
import streamlit as st
from config import secret

IDENTITY_URL = "https://identitytoolkit.googleapis.com/v1"
TOKEN_URL = "https://securetoken.googleapis.com/v1/token"

def api_key() -> str:
    key = secret("FIREBASE_API_KEY")
    if not key:
        raise RuntimeError("FIREBASE_API_KEY Streamlit Secrets bölümünde tanımlı değil.")
    return key

def _post(url: str, payload: dict) -> dict:
    try:
        response = requests.post(url, json=payload, timeout=15)
        data = response.json() if response.content else {}
    except requests.RequestException as exc:
        raise RuntimeError("Firebase sunucusuna ulaşılamadı. İnternet bağlantısını kontrol edin.") from exc
    if not response.ok:
        code = data.get("error", {}).get("message", "AUTH_ERROR")
        messages = {
            "EMAIL_EXISTS": "Bu e-posta ile zaten hesap var. Giriş yapmayı deneyin.",
            "OPERATION_NOT_ALLOWED": "Firebase Authentication içinde E-posta/Şifre sağlayıcısını etkinleştirin.",
            "INVALID_PASSWORD": "E-posta veya şifre hatalı.",
            "EMAIL_NOT_FOUND": "Bu e-posta ile kayıtlı hesap bulunamadı.",
            "INVALID_LOGIN_CREDENTIALS": "E-posta veya şifre hatalı.",
            "WEAK_PASSWORD : Password should be at least 6 characters": "Şifre en az 6 karakter olmalı.",
            "TOO_MANY_ATTEMPTS_TRY_LATER": "Çok fazla deneme yapıldı. Bir süre sonra tekrar deneyin.",
            "INVALID_API_KEY": "Firebase API anahtarı geçersiz."
        }
        raise RuntimeError(messages.get(code, f"Firebase kimlik doğrulama hatası: {code}"))
    return data

def email_sign_up(email, password):
    return _post(f"{IDENTITY_URL}/accounts:signUp?key={api_key()}",
                 {"email": email, "password": password, "returnSecureToken": True})

def email_sign_in(email, password):
    return _post(f"{IDENTITY_URL}/accounts:signInWithPassword?key={api_key()}",
                 {"email": email, "password": password, "returnSecureToken": True})

def google_start_url():
    client_id, redirect_uri = secret("GOOGLE_CLIENT_ID"), secret("GOOGLE_REDIRECT_URI")
    if not client_id or not redirect_uri:
        raise RuntimeError("Google girişi için GOOGLE_CLIENT_ID ve GOOGLE_REDIRECT_URI Streamlit Secrets içinde ayarlanmalı.")
    state, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    st.session_state.google_oauth_state = state
    st.session_state.google_pkce_verifier = verifier
    params = {"client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code",
              "scope": "openid email profile", "state": state, "code_challenge": challenge,
              "code_challenge_method": "S256", "prompt": "select_account"}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)

def google_finish(code, state):
    if not state or not secrets.compare_digest(str(state), str(st.session_state.get("google_oauth_state", ""))):
        raise RuntimeError("Google oturum doğrulaması başarısız. Lütfen yeniden deneyin.")
    redirect_uri = secret("GOOGLE_REDIRECT_URI")
    response = requests.post("https://oauth2.googleapis.com/token", data={
        "code": code, "client_id": secret("GOOGLE_CLIENT_ID"),
        "client_secret": secret("GOOGLE_CLIENT_SECRET"), "redirect_uri": redirect_uri,
        "grant_type": "authorization_code", "code_verifier": st.session_state.get("google_pkce_verifier", "")
    }, timeout=15)
    data = response.json()
    if not response.ok or not data.get("id_token"):
        raise RuntimeError("Google OAuth kodu doğrulanamadı. OAuth istemcisi ve yönlendirme adresini kontrol edin.")
    body = "id_token=" + urllib.parse.quote(data["id_token"]) + "&providerId=google.com"
    return _post(f"{IDENTITY_URL}/accounts:signInWithIdp?key={api_key()}",
                 {"postBody": body, "requestUri": redirect_uri,
                  "returnIdpCredential": True, "returnSecureToken": True})

def _set_user(result):
    st.session_state.auth_user = {"uid": result["localId"], "email": result.get("email", ""),
                                  "name": result.get("displayName", "")}
    st.session_state.auth_token = result["idToken"]
    st.session_state.refresh_token = result.get("refreshToken", "")

def logout():
    for key in list(st.session_state.keys()):
        if key.startswith(("auth_", "google_")) or key in ("refresh_token", "subject_records"):
            st.session_state.pop(key, None)

def render_auth_gate():
    qp = st.query_params
    if qp.get("error"):
        st.error("Google girişi iptal edildi veya tamamlanamadı. Yeniden deneyebilirsiniz.")
        st.query_params.clear()
    if qp.get("code") and qp.get("state") and not st.session_state.get("auth_user"):
        try:
            _set_user(google_finish(qp["code"], qp["state"]))
            st.query_params.clear()
            st.rerun()
        except Exception as exc:
            st.error(f"Google ile giriş tamamlanamadı: {exc}")
            st.query_params.clear()
    if st.session_state.get("auth_user"):
        return True

    st.markdown("""
    <div class="auth-shell">
      <div class="auth-kicker">S P E K T R A L&nbsp; N A B I Z</div>
      <div class="auth-heading">Hoş geldiniz</div>
      <div class="auth-sub">Araştırma alanınıza güvenli şekilde devam edin.</div>
    </div>
    """, unsafe_allow_html=True)
    _, center, _ = st.columns([1.3, 1.0, 1.3])
    with center:
        with st.container(border=True):
            tab1, tab2 = st.tabs(["Giriş yap", "Hesap oluştur"])
            with tab1:
                email = st.text_input("E-posta", key="login_email", placeholder="ornek@eposta.com")
                password = st.text_input("Şifre", type="password", key="login_password")
                if st.button("Giriş yap", type="primary", use_container_width=True, key="login_submit"):
                    if not email.strip() or not password:
                        st.warning("E-posta ve şifre alanlarını doldurun.")
                    else:
                        try:
                            _set_user(email_sign_in(email.strip(), password))
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
            with tab2:
                new_email = st.text_input("E-posta adresi", key="signup_email", placeholder="ornek@eposta.com")
                new_password = st.text_input("Şifre (en az 6 karakter)", type="password", key="signup_password")
                if st.button("Hesap oluştur", type="primary", use_container_width=True, key="signup_submit"):
                    if len(new_password) < 6:
                        st.warning("Şifre en az 6 karakter olmalı.")
                    elif "@" not in new_email or "." not in new_email.split("@")[-1]:
                        st.warning("Geçerli bir e-posta adresi girin.")
                    else:
                        try:
                            _set_user(email_sign_up(new_email.strip(), new_password))
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
            st.markdown('<div class="auth-or">veya</div>', unsafe_allow_html=True)
            try:
                st.link_button("Google ile devam et", google_start_url(), use_container_width=True)
            except Exception as exc:
                st.button("Google ile devam et", use_container_width=True, disabled=True, key="google_not_configured")
                st.caption(str(exc))
            st.caption("Spektral Nabız · Araştırma ve eğitim prototipi")
    return False

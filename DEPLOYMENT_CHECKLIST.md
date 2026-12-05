# Spektral Nabız — dağıtım kontrol listesi

## GitHub
- ZIP içindeki `spektral_nabiz_final` klasörünün **içeriğini** depo köküne yükleyin.
- `app.py`, modüller, `assets/` ve `zeta_component/` aynı kök seviyede olmalı.
- `.streamlit/secrets.toml` dosyasını GitHub'a koymayın. `.gitignore` bunu hariç tutar.

## Streamlit Community Cloud Secrets
Aşağıdaki değerleri uygulama > Settings > Secrets alanına girin. Örnek dosyadaki yer tutucuları gerçek değerlerle değiştirin.

```toml
FIREBASE_API_KEY = "Firebase Web API key"
FIREBASE_DB_URL = "https://spektral-nabiz-default-rtdb.europe-west1.firebasedatabase.app"
GOOGLE_CLIENT_ID = "Google OAuth Web Client ID"
GOOGLE_CLIENT_SECRET = "Google OAuth Web Client Secret"
GOOGLE_REDIRECT_URI = "https://YOUR-APP.streamlit.app"
ELEVENLABS_API_KEY = "ElevenLabs API key"
ELEVENLABS_VOICE_ID = "WxzalgG0j2cVO7dNY5bfs"
```

## Google sağlayıcısı
1. Firebase Console > Authentication > Sign-in method > Google: etkinleştir.
2. Firebase Authentication > Settings > Authorized domains: `YOUR-APP.streamlit.app` alan adını ekle.
3. Google Cloud Console > APIs & Services > Credentials: OAuth 2.0 Client ID (Web application) oluştur.
4. Authorized JavaScript origins: `https://YOUR-APP.streamlit.app`
5. Authorized redirect URIs: `GOOGLE_REDIRECT_URI` ile birebir aynı adres.
6. Google OAuth Client ID/Secret'i hem Firebase Google sağlayıcısında istendiği şekilde hem Streamlit Secrets'te kullanın.
7. Değişikliklerden sonra Streamlit uygulamasını reboot edin.

## Zeta
- Site HTTPS olmalı; Chrome veya Edge önerilir.
- Zeta panelinde mikrofon düğmesine basarak tarayıcı iznini verin.
- İki alkıştan sonra “Zeta” ve komutunuzu söyleyin.
- Örnek: “Zeta, mevcut test sinyali modunu etkinleştir.”
- ElevenLabs sesli yanıt üretir. Konuşmayı yazıya çevirme işlemi tarayıcı Web Speech API tarafından yapılır.
- Tarayıcı otomatik ses oynatmayı engellerse sayfadaki ses oynatıcısında oynat düğmesine basın.

## Kontrol
- `python -m py_compile *.py`
- Zeta bileşenindeki JavaScript, güncelleme sırasında Node.js `--check` ile sözdizimi kontrolünden geçirilmiştir.
- Gerçek Firebase OAuth, gerçek mikrofon, ElevenLabs API kotası ve ESP32 bağlantısı dağıtılmış ortamda ayrıca denenmelidir.

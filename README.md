# Spektral Nabız — modüler Streamlit uygulaması

## Kurulum
1. Python 3.10 veya üzeri kurun.
2. Proje klasöründe `pip install -r requirements.txt` çalıştırın.
3. `.streamlit/secrets.toml.example` dosyasını `.streamlit/secrets.toml` olarak kopyalayıp anahtarları doldurun.
4. Firebase Authentication içinde Email/Password ve Google sağlayıcılarını etkinleştirin.
5. Google Cloud Console'da OAuth Web Client oluşturun. Yetkili yönlendirme URI'sine uygulamanızın tam HTTPS adresini ekleyin.
6. `streamlit run app.py` komutuyla çalıştırın.

## Firebase Realtime Database kuralları
Firebase Authentication etkinleştirilmeden kullanıcıya özel kayıt alanını açmayın. Başlangıç kuralı:

```json
{
  "rules": {
    "users": {
      "$uid": {
        ".read": "auth != null && auth.uid === $uid",
        ".write": "auth != null && auth.uid === $uid"
      }
    },
    "gruplar": {
      ".read": "auth != null",
      ".write": false
    }
  }
}
```

ESP32'nin yazdığı `gruplar` yolunu mevcut kurulumda anonim yazılabilir bırakmayın. Cihaz kimlik doğrulaması ve ayrı bir yazma endpoint'i kurun. Bu örnek uygulama eski `/gruplar/{group_id}` yolunu salt-okunur uyumluluk amacıyla okumaktadır.

## Önemli
- `secrets.toml` dosyasını GitHub'a yüklemeyin; `.gitignore` içine ekleyin.
- Google girişinin çalışması için Firebase Authentication > Google sağlayıcısı ve Google OAuth istemcisi aynı proje için doğru yapılandırılmalıdır.
- Zeta'nın mikrofon özelliği HTTPS gerektirir ve kullanıcı düğmeye bastığında izin ister. İki alkış algılama ve Web Speech API desteği tarayıcıya/cihaza bağlıdır; Chrome/Edge önerilir.
- ElevenLabs seslendirme isteği API kredisi tüketir.
- EKG analiz algoritması araştırma prototipidir, klinik kullanım için doğrulanmış değildir.
- 60 saniyeden kısa kayıtlarda HRV SDNN/RMSSD raporlanmaz. Bu, tüm HRV protokollerinin evrensel alt sınırı değildir; bu uygulamada yanlış güven izlenimini azaltan muhafazakâr bir ürün kuralıdır.


## Sürüm notu
Profil menüsü temel hesap bilgisini gösterir; profil fotoğrafı/görünen ad kalıcı bulut profiline henüz yazılmaz. Zeta animasyonu örnek merkez işaret ve bağımsız CSS halkalarıyla çizilir; orijinal logo görselini bileşene yerleştirmek için `assets/logo.png` dosyasını ekleyip bileşen içindeki merkez işaretini görselle değiştirin.


## Logo ve Zeta arayüzü güncellemesi

- `assets/logo.png`: Streamlit sol menüsünde kullanılan proje logosu.
- `zeta_component/logo.png`: Zeta animasyon panelinde kullanılan aynı logo.
- `zeta_component/index.html`: Orbit animasyonları, metalik görünüm, mikrofon ve ses seviyesi çubukları.

**Logo değiştirme:** Yeni logoyu kare PNG olarak `assets/logo.png` ve `zeta_component/logo.png` dosyalarının üzerine koy. İki dosya da aynı görsel olmalı. Tarayıcı önbelleği nedeniyle dağıtımdan sonra sayfayı Ctrl+F5 ile yenile.

**Mikrofon:** Site HTTPS üzerinden açılmalı. Tarayıcıda mikrofon izni verilmelidir. Bu arayüz Web Speech API destekleyen Chrome/Edge masaüstü tarayıcıları hedefler. İki alkış algılama eşikleri ortam akustiğine ve mikrofona göre değişebilir; her cihazda aynı sonucu garanti etmek mümkün değildir.

**Dağıtım:** ZIP içeriğini GitHub deposunun kök dizinine çıkarıp mevcut dosyalarla değiştir. `.streamlit/secrets.toml` dosyasını GitHub'a yükleme; gerçek anahtarları Streamlit Cloud Secrets alanında tut.


## Zeta sesli kontrol — güncel sürüm
- Mikrofon izni, Zeta panelindeki düğmeye kullanıcı tarafından basıldığında istenir.
- Ses seviyesi görselleştirmesi Web Audio API ile çalışır; alkış tetikleme eşikleri farklı mikrofon ve oda akustiğine göre değişebilir.
- İki alkıştan sonra Web Speech API ile Türkçe konuşma tanıma başlatılır. Güncel Chrome/Edge ve HTTPS önerilir.
- Desteklenen komut örnekleri: “Zeta, mevcut test sinyali modunu etkinleştir”, “Zeta, test sinyalini durdur”, “Zeta, veriyi analiz et”, “Zeta, geçmiş raporları aç”, “Zeta, deneği bitir”.
- Komut algılama, Streamlit tarafında uygulanan eylemden ayrıdır. Test modu uygulama durumuna bağlanmıştır. Denek kaydetme komutu yalnızca geçerli ölçüm varsa kayıt yapar.
- ElevenLabs yalnızca sesli yanıt üretir (TTS). Mikrofon sesini tanıyan sistem ElevenLabs değildir; tarayıcının Web Speech API'sidir. ElevenLabs anahtarı ve ses kimliği Streamlit Secrets'te tanımlanmalıdır.

## Google ile giriş kurulumu
1. Firebase Console > Authentication > Sign-in method > Google sağlayıcısını etkinleştirin.
2. Firebase Authentication > Settings > Authorized domains alanına Streamlit uygulamanızın host adını ekleyin.
3. Google Cloud Console > APIs & Services > Credentials içinde OAuth 2.0 Client ID türünü **Web application** seçerek oluşturun.
4. Authorized JavaScript origins alanına Streamlit uygulamasının HTTPS kök adresini ekleyin.
5. Authorized redirect URIs alanına `GOOGLE_REDIRECT_URI` olarak kullanacağınız tam HTTPS uygulama adresini ekleyin.
6. OAuth Client ID ve Client Secret değerlerini Streamlit Cloud > App > Settings > Secrets alanına girin.
7. Firebase Google sağlayıcısının istediği OAuth istemci bilgileriyle Google Cloud OAuth istemcisinin aynı Firebase projesine ait olduğundan emin olun.

Örnek Streamlit Secrets:
```toml
FIREBASE_API_KEY = "..."
FIREBASE_DB_URL = "https://spektral-nabiz-default-rtdb.europe-west1.firebasedatabase.app"
GOOGLE_CLIENT_ID = "...apps.googleusercontent.com"
GOOGLE_CLIENT_SECRET = "..."
GOOGLE_REDIRECT_URI = "https://uygulamanizin-adresi.streamlit.app"
ELEVENLABS_API_KEY = "..."
ELEVENLABS_VOICE_ID = "..."
```
Bu değerleri GitHub'a koymayın. Gerçek değerleri yalnızca Streamlit Secrets içinde saklayın.

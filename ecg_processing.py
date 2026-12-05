from __future__ import annotations
from typing import Any
import numpy as np

def parse_samples(raw: Any) -> np.ndarray:
    if raw is None:
        return np.array([], dtype=float)
    if isinstance(raw, dict):
        def key_fn(item):
            k = str(item[0])
            return (0, int(k)) if k.isdigit() else (1, k)
        return parse_samples([v for _, v in sorted(raw.items(), key=key_fn)])
    if isinstance(raw, (list, tuple, np.ndarray)):
        out = []
        for x in raw:
            try:
                v = float(x)
                if np.isfinite(v):
                    out.append(v)
            except (TypeError, ValueError):
                continue
        return np.asarray(out, dtype=float)
    if isinstance(raw, str):
        return parse_samples(raw.replace(";", ",").split(","))
    return np.array([], dtype=float)

def assess_signal_quality(samples: np.ndarray) -> tuple[str, bool]:
    if samples.size < 100:
        return "Yetersiz örnek sayısı (en az 100 örnek gerekli)", False
    if not np.all(np.isfinite(samples)):
        return "Geçersiz sayısal değerler", False
    if float(np.std(samples)) < 1e-6:
        return "Düz sinyal / sensör temassızlığı olasılığı", False
    if np.mean((samples <= 2) | (samples >= 4093)) > 0.10:
        return "ADC doygunluğu / kırpılma", False
    return "Ön kontrol uygun", True

def moving_average(samples: np.ndarray, fs: float, enabled: bool = True) -> np.ndarray:
    if not enabled or samples.size < 5:
        return samples.copy()
    width = max(2, min(5, int(round(fs * 0.015))))
    kernel = np.ones(width, dtype=float) / width
    padded = np.pad(samples, (width // 2, width - 1 - width // 2), mode="edge")
    return np.convolve(padded, kernel, mode="valid")

def detect_r_peaks(samples: np.ndarray, fs: float) -> tuple[np.ndarray, np.ndarray]:
    """Basit prototip dedektörü. Klinik doğrulama yerine geçmez."""
    if samples.size < max(100, int(fs * 2)) or fs < 20 or fs > 2000:
        return np.array([], dtype=int), samples.copy()
    centered = samples - np.median(samples)
    # Kısa hareketli ortalama ile yüksek frekanslı gürültüyü sınırlama.
    width = max(1, int(round(fs * 0.025)))
    kernel = np.ones(width, dtype=float) / width
    smooth = np.convolve(centered, kernel, mode="same")
    # Tepe adayları için robust eşik ve fizyolojik olmayan yakın tepeleri engelleme.
    med = np.median(smooth)
    mad = np.median(np.abs(smooth - med)) * 1.4826
    threshold = med + max(3.0 * mad, 0.12 * float(np.ptp(smooth)), 1e-9)
    min_distance = max(1, int(fs * 0.30))
    candidates = np.where((smooth[1:-1] > smooth[:-2]) &
                          (smooth[1:-1] >= smooth[2:]) &
                          (smooth[1:-1] > threshold))[0] + 1
    peaks = []
    for idx in candidates:
        if not peaks or idx - peaks[-1] >= min_distance:
            peaks.append(int(idx))
        elif smooth[idx] > smooth[peaks[-1]]:
            peaks[-1] = int(idx)
    return np.asarray(peaks, dtype=int), smooth

def analyze_ecg_signal(samples: np.ndarray, fs: float = 100.0) -> dict:
    samples = np.asarray(samples, dtype=float)
    quality, ok = assess_signal_quality(samples)
    invalid = {
        "is_valid": False, "quality": quality, "bpm": None,
        "sdnn_ms": None, "rmssd_ms": None, "peaks": np.array([], dtype=int),
        "filtered": samples, "state_label": "Geçersiz ölçüm",
        "recommended_hz": None, "rr_count": 0,
        "measurement_note": "Yeterli ve güvenilir veri olmadan metrik üretilmedi."
    }
    if not ok or not np.isfinite(fs) or fs <= 0:
        return invalid
    peaks, filtered = detect_r_peaks(samples, fs)
    if len(peaks) < 3:
        invalid.update({"quality": "Yetersiz R tepesi: en az 3 tepe gerekli",
                        "filtered": filtered, "peaks": peaks})
        return invalid
    rr = np.diff(peaks) / fs * 1000.0
    # 300–2000 ms dışındaki RR aralıkları fizyolojik aralık dışı/artefakt kabul edilir.
    valid_rr = rr[(rr >= 300.0) & (rr <= 2000.0)]
    if len(valid_rr) < 2:
        invalid.update({"quality": "Geçerli RR aralığı yetersiz",
                        "filtered": filtered, "peaks": peaks, "rr_count": int(len(valid_rr))})
        return invalid
    # Uç değerlerin ölçümü bozmasını önlemek için medyan temelli kaba artefakt filtresi.
    median_rr = float(np.median(valid_rr))
    valid_rr = valid_rr[np.abs(valid_rr - median_rr) <= max(200.0, 0.20 * median_rr)]
    if len(valid_rr) < 2:
        invalid.update({"quality": "Artefakt temizliği sonrası RR verisi yetersiz",
                        "filtered": filtered, "peaks": peaks, "rr_count": int(len(valid_rr))})
        return invalid
    bpm = 60000.0 / float(np.mean(valid_rr))
    sdnn = float(np.std(valid_rr, ddof=1)) if len(valid_rr) >= 2 else None
    diffs = np.diff(valid_rr)
    rmssd = float(np.sqrt(np.mean(diffs ** 2))) if len(diffs) >= 1 else None
    # Kısa kayıtların HRV için uygunluğu ayrıca raporlanır; 1 dakikadan kısa kayıtlar
    # standart kısa dönem HRV değerlendirmesi olarak sunulmaz.
    duration_sec = len(samples) / fs
    if duration_sec < 60:
        return {
            **invalid, "is_valid": True, "hrv_valid": False,
            "quality": "Ritim tahmini hesaplandı; HRV için kayıt süresi kısa",
            "filtered": filtered, "peaks": peaks, "bpm": round(bpm, 1),
            "sdnn_ms": None, "rmssd_ms": None, "rr_count": int(len(valid_rr)),
            "state_label": "BPM hesaplandı; HRV değerlendirmesi için yetersiz süre",
            "measurement_note": "BPM yalnızca prototip ritim tahminidir. Kayıt 60 saniyeden kısa olduğu için SDNN/RMSSD raporlanmadı."
        }
    state = "Ritim ölçümü tamamlandı"
    return {
        "is_valid": True, "hrv_valid": True, "quality": "Analiz ön kontrolleri geçti",
        "bpm": round(bpm, 1), "sdnn_ms": round(sdnn, 1),
        "rmssd_ms": round(rmssd, 1), "peaks": peaks, "filtered": filtered,
        "state_label": state, "recommended_hz": None,
        "rr_count": int(len(valid_rr)),
        "measurement_note": "Bu prototipte otomatik R tepesi bulma algoritması klinik olarak doğrulanmamıştır."
    }

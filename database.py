from __future__ import annotations
import requests
from config import FIREBASE_DB_URL, secret

def _db_url() -> str:
    return secret("FIREBASE_DB_URL", FIREBASE_DB_URL).rstrip("/")

def fetch_group_data(group_id: str, uid: str | None = None, id_token: str | None = None, timeout: float = 4.0):
    # Öncelik kullanıcıya ait alan; eski ESP32 akışı için ortak gruplar yolu salt-okunur yedek.
    paths = []
    if uid:
        paths.append(f"/users/{uid}/groups/{group_id}.json")
    paths.append(f"/gruplar/{group_id}.json")
    last = "Veri bulunamadı"
    for path in paths:
        try:
            separator = "&" if "?" in path else "?"
            auth_query = f"{separator}auth={id_token}" if id_token else ""
            response = requests.get(_db_url() + path + auth_query, timeout=timeout)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, dict) and data:
                    packet = extract_latest_packet(data)
                    if packet:
                        return packet, "Firebase bağlantısı aktif", True
            else:
                last = f"HTTP {response.status_code}"
        except requests.RequestException as exc:
            last = f"Bağlantı hatası: {type(exc).__name__}"
    return None, last, False

def extract_latest_packet(data):
    if not isinstance(data, dict):
        return None
    if "samples" in data:
        return data
    for key in ("son_veri", "live", "paket", "current"):
        value = data.get(key)
        if isinstance(value, dict) and "samples" in value:
            return value
    packets = [(str(k), v) for k, v in data.items()
               if isinstance(v, dict) and "samples" in v]
    if not packets:
        return None
    def sort_key(item):
        packet = item[1]
        try:
            return (float(packet.get("timestamp", packet.get("seq", 0))), item[0])
        except (TypeError, ValueError):
            return (0.0, item[0])
    return sorted(packets, key=sort_key)[-1][1]

def save_subject_records(uid: str, records: list[dict], id_token: str):
    if not uid or not id_token:
        raise ValueError("Kullanıcı kimliği doğrulanamadı.")
    url = f"{_db_url()}/users/{uid}/subject_records.json?auth={id_token}"
    response = requests.put(url, json=records, timeout=8)
    response.raise_for_status()
    return response.json()

def load_subject_records(uid: str, id_token: str):
    if not uid or not id_token:
        return []
    url = f"{_db_url()}/users/{uid}/subject_records.json?auth={id_token}"
    response = requests.get(url, timeout=8)
    if response.status_code == 200 and isinstance(response.json(), list):
        return response.json()
    return []

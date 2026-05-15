# Dashboard Pemantauan Suhu dan Kelembapan

Dashboard web Full-Stack IoT untuk menerima data ESP32, menyimpan histori sensor, menampilkan monitoring real-time, mengirim alert Discord berbasis state, mengambil cuaca outdoor Semarang, dan menyediakan chatbot Gemini 2.5 Flash dengan context injection data historis.

## Arsitektur File

```text
.
├── app.py                         # Entry point Flask
├── requirements.txt               # Dependensi Python
├── .env.example                   # Template environment variables
└── app/
    ├── __init__.py                # App factory dan registrasi blueprint
    ├── config.py                  # Konfigurasi dari .env
    ├── extensions.py              # Inisialisasi SQLAlchemy
    ├── models.py                  # Model SensorReading dan AlertState
    ├── routes/
    │   ├── api.py                 # REST API ingestion, data, weather, chat
    │   └── web.py                 # Route halaman dashboard
    ├── services/
    │   ├── ai.py                  # Integrasi Gemini + context injection
    │   ├── alerting.py            # State-based Discord webhook alerting
    │   ├── stats.py               # Query histori, statistik, timestamp parser
    │   └── weather.py             # Integrasi OpenWeatherMap Semarang
    ├── static/
    │   ├── css/styles.css         # UI responsif
    │   └── js/dashboard.js        # Chart, export CSV/PDF, chat, speech-to-text
    └── templates/index.html       # Markup dashboard
```

## Langkah Pembuatan dan Menjalankan

1. Buat virtual environment dan install dependensi.

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Salin `.env.example` menjadi `.env`, lalu isi nilai rahasia.

   ```bash
   cp .env.example .env
   ```

3. Jalankan Flask.

   ```bash
   python app.py
   ```

4. Buka dashboard di `http://localhost:5000`.

5. Contoh payload ESP32 ke endpoint ingestion.

   ```http
   POST /api/ingest
   Content-Type: application/json

   {
     "temperature": 30.4,
     "humidity": 68.1,
     "timestamp": "2026-05-15T09:30:00Z"
   }
   ```

## Endpoint Utama

| Method | Path | Fungsi |
| --- | --- | --- |
| `POST` | `/api/ingest` | Menerima data `temperature`, `humidity`, dan timestamp opsional dari ESP32. |
| `GET` | `/api/readings/latest` | Mengambil data sensor terbaru. |
| `GET` | `/api/readings?range=live\|1h\|3h\|12h\|24h` | Mengambil histori dan statistik untuk grafik. |
| `GET` | `/api/weather/outdoor` | Mengambil suhu outdoor Semarang dari OpenWeatherMap. |
| `POST` | `/api/chat` | Mengirim pertanyaan ke Gemini 2.5 Flash dengan konteks sensor tersembunyi. |

## Catatan Keamanan

- `DISCORD_WEBHOOK_URL`, `OPENWEATHER_API_KEY`, `GEMINI_API_KEY`, dan secret Flask disimpan di `.env`, bukan di kode.
- File `.env` sudah diabaikan oleh Git melalui `.gitignore`.
- Alert Discord memakai state `AlertState`, sehingga tidak spam: alert kritis dikirim satu kali saat melewati ambang, eskalasi minimal setiap 5 menit, dan resolusi hijau satu kali saat suhu normal kembali.
- Export CSV/PDF dilakukan sepenuhnya di frontend dari data grafik saat ini agar backend dan AI tidak terbebani.

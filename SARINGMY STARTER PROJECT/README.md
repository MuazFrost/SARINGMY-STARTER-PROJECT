# SARINGMY
Prototype web untuk analisis awal mesej dan URL mencurigakan.

## Jalankan
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\\Scripts\\activate
pip install -r requirements.txt
python app.py
```
Buka http://127.0.0.1:5000

## Fungsi
- Analisis mesej dan URL menggunakan rule-based heuristics.
- Skor risiko 0–100 dan penjelasan.
- Sejarah imbasan menggunakan SQLite.
- Dashboard responsive.

## Batasan
Ini prototaip heuristik, bukan pengesah scam rasmi dan tidak menjamin URL selamat. Server tidak membuka URL yang dimasukkan. Gunakan sampel sintetik untuk demo; jangan masukkan OTP, kata laluan atau data peribadi.

from flask import Flask, render_template, request, jsonify
import sqlite3, re
from urllib.parse import urlparse
from datetime import datetime

app = Flask(__name__)
DB = "saringmy.db"

def init_db():
    with sqlite3.connect(DB) as c:
        c.execute('''CREATE TABLE IF NOT EXISTS scans (
        id INTEGER PRIMARY KEY AUTOINCREMENT, scan_type TEXT, content TEXT,
        score INTEGER, level TEXT, reasons TEXT, created_at TEXT)''')

def level(score):
    return "CRITICAL" if score >= 75 else "HIGH" if score >= 50 else "MEDIUM" if score >= 25 else "LOW"

def analyze_message(text):
    rules = [
      (r'\b(otp|tac|pin)\b',25,'Meminta OTP, TAC atau PIN.'),
      (r'\b(password|kata laluan|kata sandi)\b',25,'Meminta kata laluan.'),
      (r'(akaun.{0,25}(disekat|dibekukan)|account.{0,25}(blocked|suspended))',20,'Mengugut akaun akan disekat.'),
      (r'\b(segera|urgent|immediately|24 jam)\b',10,'Menggunakan tekanan masa.'),
      (r'\b(hadiah|menang|tahniah|prize|winner|giveaway)\b',10,'Menawarkan hadiah atau kemenangan.'),
      (r'\b(pindahkan|transfer|bayar sekarang|payment required)\b',15,'Meminta bayaran atau pemindahan wang.'),
      (r'\b(kerja dari rumah|komisen tinggi|pulangan dijamin|guaranteed return)\b',10,'Tawaran kerja atau pulangan yang terlalu menarik.'),
      (r'https?://|www\.',10,'Mengandungi pautan.')
    ]
    score, reasons = 0, []
    for pattern, points, reason in rules:
        if re.search(pattern, text, re.I):
            score += points
            reasons.append(reason)
    if not reasons:
        reasons.append('Tiada corak risiko utama dikesan oleh pemeriksaan asas.')
    return score if score <= 100 else 100, reasons

def analyze_url(value):
    raw = value.strip()
    p = urlparse(raw if '://' in raw else 'https://' + raw)
    host = (p.hostname or '').lower()
    score, reasons = 0, []
    if not host or '.' not in host:
        score += 35; reasons.append('Format domain luar biasa.')
    if p.scheme != 'https':
        score += 10; reasons.append('Pautan tidak menggunakan HTTPS.')
    if re.fullmatch(r'\d{1,3}(?:\.\d{1,3}){3}', host):
        score += 35; reasons.append('Menggunakan alamat IP dan bukan nama domain.')
    if len(host) > 35:
        score += 10; reasons.append('Nama domain sangat panjang.')
    if host.count('-') >= 3:
        score += 10; reasons.append('Domain mempunyai banyak tanda sempang.')
    words = [w for w in ['login','verify','secure','update','claim','gift','bank','payment'] if w in host]
    if words:
        score += min(20, 10 + 2*len(words))
        reasons.append('Perkataan sensitif pada domain: ' + ', '.join(words) + '.')
    if '@' in raw:
        score += 25; reasons.append('URL mengandungi simbol @.')
    if not reasons:
        reasons.append('Tiada corak URL berisiko utama dikesan.')
    return min(score,100), reasons

def advice_for(level_name):
    return {
      'LOW':'Tiada petunjuk utama dikesan. Sahkan identiti pengirim melalui saluran rasmi.',
      'MEDIUM':'Berhati-hati. Jangan klik pautan atau kongsi maklumat peribadi sebelum pengesahan.',
      'HIGH':'Risiko tinggi berdasarkan corak yang dikesan. Jangan buat bayaran atau beri OTP.',
      'CRITICAL':'Hentikan interaksi. Hubungi organisasi melalui nombor atau laman rasmi.'
    }[level_name]

@app.route('/')
def home():
    with sqlite3.connect(DB) as c:
        c.row_factory = sqlite3.Row
        total = c.execute('SELECT COUNT(*) n FROM scans').fetchone()['n']
        high = c.execute('SELECT COUNT(*) n FROM scans WHERE score >= 50').fetchone()['n']
        recent = c.execute('SELECT * FROM scans ORDER BY id DESC LIMIT 6').fetchall()
    return render_template('index.html', total=total, high=high, recent=recent)

@app.post('/api/analyze')
def analyze():
    data = request.get_json(silent=True) or {}
    kind = data.get('type','message')
    value = (data.get('content') or '').strip()
    if not value: return jsonify(error='Sila masukkan teks atau URL.'), 400
    if len(value) > 5000: return jsonify(error='Had input ialah 5,000 aksara.'), 400
    score, reasons = analyze_url(value) if kind == 'url' else analyze_message(value)
    kind = 'url' if kind == 'url' else 'message'
    risk = level(score)
    advice = advice_for(risk)
    created = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with sqlite3.connect(DB) as c:
        cur = c.execute('INSERT INTO scans(scan_type,content,score,level,reasons,created_at) VALUES(?,?,?,?,?,?)',
                        (kind,value[:1000],score,risk,'||'.join(reasons),created))
        scan_id = cur.lastrowid
    return jsonify(id=scan_id,type=kind,score=score,level=risk,reasons=reasons,advice=advice,created_at=created)

@app.get('/api/history')
def history():
    with sqlite3.connect(DB) as c:
        c.row_factory = sqlite3.Row
        rows = c.execute('SELECT id,scan_type,content,score,level,created_at FROM scans ORDER BY id DESC LIMIT 20').fetchall()
    return jsonify([dict(r) for r in rows])

if __name__ == '__main__':
    init_db()
    app.run(debug=True)

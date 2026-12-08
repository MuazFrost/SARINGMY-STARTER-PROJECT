let scanType = 'message';

const input = document.getElementById('scan-input');
const button = document.getElementById('scan-button');
const error = document.getElementById('error-message');

document.querySelectorAll('.tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach((item) => {
      item.classList.remove('active');
      item.setAttribute('aria-selected', 'false');
    });

    tab.classList.add('active');
    tab.setAttribute('aria-selected', 'true');
    scanType = tab.dataset.type;

    document.getElementById('input-label').textContent = scanType === 'url'
      ? 'PASTE URL TO CHECK'
      : 'PASTE SUSPICIOUS MESSAGE';
    input.placeholder = scanType === 'url'
      ? 'Contoh: http://example-login-verify.com'
      : 'Contoh: Tahniah! Anda memenangi hadiah...';
    input.focus();
  });
});

input.addEventListener('input', () => {
  document.getElementById('char-count').textContent = `${input.value.length} / 5000`;
});

button.addEventListener('click', async () => {
  error.textContent = '';

  if (!input.value.trim()) {
    error.textContent = 'Sila masukkan kandungan untuk dianalisis.';
    input.focus();
    return;
  }

  button.disabled = true;
  button.textContent = 'Analyzing...';

  try {
    const response = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type: scanType, content: input.value })
    });
    const data = await response.json();

    if (!response.ok) {
      throw Error(data.error);
    }

    showResult(data);
    await refreshHistory();
  } catch (caughtError) {
    error.textContent = caughtError.message;
  } finally {
    button.disabled = false;
    button.textContent = 'Analyze threat';
  }
});

function showResult(data) {
  const resultCard = document.getElementById('result-card');
  resultCard.classList.remove('hidden');

  const badge = document.getElementById('result-level');
  badge.textContent = `${data.level} RISK`;
  badge.className = `risk-badge ${data.level.toLowerCase()}`;

  document.getElementById('score-value').textContent = data.score;
  document.getElementById('score-ring').style.background =
    `conic-gradient(#7257e8 ${data.score * 3.6}deg, #e8eaf2 0deg)`;

  const reasonList = document.getElementById('reason-list');
  reasonList.innerHTML = '';
  data.reasons.forEach((reason) => {
    const item = document.createElement('li');
    item.textContent = reason;
    reasonList.appendChild(item);
  });

  document.getElementById('advice-text').textContent = data.advice;
  resultCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

async function refreshHistory() {
  const response = await fetch('/api/history');
  const rows = await response.json();
  const body = document.getElementById('history-body');
  body.innerHTML = '';

  if (!rows.length) {
    body.innerHTML = '<tr><td colspan="4">Belum ada imbasan.</td></tr>';
    return;
  }

  rows.forEach((row) => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td></td>
      <td></td>
      <td><b class="risk-${row.level.toLowerCase()}">${row.level}</b></td>
      <td></td>
    `;
    tr.children[0].textContent = row.scan_type.toUpperCase();
    tr.children[1].textContent = row.content.slice(0, 70);
    tr.children[3].textContent = row.created_at;
    body.appendChild(tr);
  });
}

document.getElementById('refresh-history').addEventListener('click', refreshHistory);

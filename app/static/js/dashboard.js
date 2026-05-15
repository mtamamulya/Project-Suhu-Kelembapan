const els = {
  tempValue: document.getElementById('tempValue'),
  humidityValue: document.getElementById('humidityValue'),
  lastUpdated: document.getElementById('lastUpdated'),
  statusBadge: document.getElementById('statusBadge'),
  indoorTemp: document.getElementById('indoorTemp'),
  outdoorTemp: document.getElementById('outdoorTemp'),
  deltaTemp: document.getElementById('deltaTemp'),
  outdoorDesc: document.getElementById('outdoorDesc'),
  rangeSelect: document.getElementById('rangeSelect'),
  statMin: document.getElementById('statMin'),
  statMax: document.getElementById('statMax'),
  statAvg: document.getElementById('statAvg'),
  statTotal: document.getElementById('statTotal'),
  chatLog: document.getElementById('chatLog'),
  chatForm: document.getElementById('chatForm'),
  chatInput: document.getElementById('chatInput'),
  micButton: document.getElementById('micButton'),
};

const state = { readings: [], outdoor: null, historyChart: null };
const fmtNumber = (value, digits = 1) => Number.isFinite(value) ? value.toFixed(digits) : '--';
const fmtDate = (iso) => new Intl.DateTimeFormat('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit', day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date(iso));

function temperatureStatus(temp) {
  if (temp < 22) return { text: 'Dingin', cls: 'status--cold', color: '#3b82f6' };
  if (temp < 29) return { text: 'Normal', cls: 'status--normal', color: '#22c55e' };
  if (temp < 32) return { text: 'Hangat', cls: 'status--warm', color: '#facc15' };
  return { text: 'Panas', cls: 'status--hot', color: '#ef4444' };
}

function drawGauge(canvasId, value, max, color) {
  const canvas = document.getElementById(canvasId);
  const ctx = canvas.getContext('2d');
  const width = canvas.width;
  const height = canvas.height;
  const cx = width / 2;
  const cy = height - 8;
  const radius = Math.min(width / 2 - 20, height - 16);
  ctx.clearRect(0, 0, width, height);
  ctx.lineWidth = 18;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.strokeStyle = 'rgba(255,255,255,.12)';
  ctx.arc(cx, cy, radius, Math.PI, 0);
  ctx.stroke();
  const safeValue = Math.max(0, Math.min(value || 0, max));
  ctx.beginPath();
  ctx.strokeStyle = color;
  ctx.arc(cx, cy, radius, Math.PI, Math.PI + (safeValue / max) * Math.PI);
  ctx.stroke();
}

async function getJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

function updateRealtime(reading) {
  if (!reading) return;
  const temp = Number(reading.temperature);
  const humidity = Number(reading.humidity);
  const status = temperatureStatus(temp);
  els.tempValue.textContent = fmtNumber(temp);
  els.humidityValue.textContent = fmtNumber(humidity);
  els.lastUpdated.textContent = `Update terakhir: ${fmtDate(reading.recorded_at)}`;
  els.statusBadge.textContent = status.text;
  els.statusBadge.className = `status ${status.cls}`;
  els.indoorTemp.textContent = `${fmtNumber(temp)} °C`;
  drawGauge('tempGauge', temp, 50, status.color);
  drawGauge('humidityGauge', humidity, 100, '#38bdf8');
  renderComparison();
}

function renderComparison() {
  const latest = state.readings.at(-1);
  if (!state.outdoor) return;
  const outdoorTemp = Number(state.outdoor.temperature);
  els.outdoorTemp.textContent = Number.isFinite(outdoorTemp) ? `${fmtNumber(outdoorTemp)} °C` : '-- °C';
  els.outdoorDesc.textContent = state.outdoor.error || `${state.outdoor.city} • ${state.outdoor.description || 'cuaca real-time'}`;
  if (latest && Number.isFinite(outdoorTemp)) {
    const delta = Number(latest.temperature) - outdoorTemp;
    els.deltaTemp.textContent = `ΔT ${delta >= 0 ? '+' : ''}${fmtNumber(delta)} °C`;
  }
}

function initChart() {
  const ctx = document.getElementById('historyChart');
  state.historyChart = new Chart(ctx, {
    type: 'line',
    data: { labels: [], datasets: [
      { label: 'Suhu (°C)', data: [], borderColor: '#ef4444', backgroundColor: 'rgba(239,68,68,.12)', tension: .35, yAxisID: 'y' },
      { label: 'Kelembapan (%)', data: [], borderColor: '#38bdf8', backgroundColor: 'rgba(56,189,248,.12)', tension: .35, yAxisID: 'y1' },
    ]},
    options: { responsive: true, interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left' }, y1: { position: 'right', grid: { drawOnChartArea: false } } } }
  });
}

function updateHistory(payload) {
  state.readings = payload.readings || [];
  const labels = state.readings.map((row) => new Date(row.recorded_at).toLocaleTimeString('id-ID'));
  state.historyChart.data.labels = labels;
  state.historyChart.data.datasets[0].data = state.readings.map((row) => row.temperature);
  state.historyChart.data.datasets[1].data = state.readings.map((row) => row.humidity);
  state.historyChart.update('none');

  const stats = payload.stats || {};
  els.statMin.textContent = `${fmtNumber(stats.temperature?.min)} °C / ${fmtNumber(stats.humidity?.min)} %`;
  els.statMax.textContent = `${fmtNumber(stats.temperature?.max)} °C / ${fmtNumber(stats.humidity?.max)} %`;
  els.statAvg.textContent = `${fmtNumber(stats.temperature?.avg)} °C / ${fmtNumber(stats.humidity?.avg)} %`;
  els.statTotal.textContent = stats.total ?? 0;
  updateRealtime(state.readings.at(-1));
}

async function refreshData() {
  const [history, outdoor] = await Promise.all([
    getJson(`/api/readings?range=${encodeURIComponent(els.rangeSelect.value)}`),
    getJson('/api/weather/outdoor'),
  ]);
  state.outdoor = outdoor;
  updateHistory(history);
}

function exportCsv() {
  const header = ['timestamp', 'temperature_c', 'humidity_percent'];
  const rows = state.readings.map((row) => [row.recorded_at, row.temperature, row.humidity]);
  const csv = [header, ...rows].map((row) => row.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
  const link = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: `sensor-${els.rangeSelect.value}.csv` });
  link.click();
  URL.revokeObjectURL(link.href);
}

function exportPdf() {
  const { jsPDF } = window.jspdf;
  const pdf = new jsPDF();
  pdf.setFontSize(16);
  pdf.text('Export Data Grafik Sensor', 14, 16);
  pdf.setFontSize(10);
  pdf.text(`Range: ${els.rangeSelect.value} | Total: ${state.readings.length}`, 14, 24);
  let y = 34;
  state.readings.slice(-38).forEach((row) => {
    pdf.text(`${fmtDate(row.recorded_at)}   ${fmtNumber(row.temperature)} C   ${fmtNumber(row.humidity)} %`, 14, y);
    y += 6;
  });
  pdf.save(`sensor-${els.rangeSelect.value}.pdf`);
}

function addBubble(text, role) {
  const bubble = document.createElement('div');
  bubble.className = `bubble ${role}`;
  bubble.textContent = text;
  els.chatLog.appendChild(bubble);
  els.chatLog.scrollTop = els.chatLog.scrollHeight;
  return bubble;
}

async function sendChat(message) {
  addBubble(message, 'user');
  const loading = addBubble('Menganalisis data sensor...', 'bot');
  try {
    const data = await getJson('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message }) });
    loading.textContent = data.reply || data.error || 'Tidak ada respons.';
  } catch (error) {
    loading.textContent = `Gagal menghubungi AI: ${error.message}`;
  }
}

function setupSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    els.micButton.disabled = true;
    els.micButton.title = 'Browser tidak mendukung Web Speech API';
    return;
  }
  const recognition = new SpeechRecognition();
  recognition.lang = 'id-ID';
  recognition.interimResults = false;
  recognition.onstart = () => els.micButton.classList.add('listening');
  recognition.onend = () => els.micButton.classList.remove('listening');
  recognition.onresult = (event) => { els.chatInput.value = event.results[0][0].transcript; els.chatInput.focus(); };
  els.micButton.addEventListener('click', () => recognition.start());
}

document.addEventListener('DOMContentLoaded', () => {
  initChart();
  setupSpeechRecognition();
  els.rangeSelect.addEventListener('change', refreshData);
  document.getElementById('exportCsv').addEventListener('click', exportCsv);
  document.getElementById('exportPdf').addEventListener('click', exportPdf);
  els.chatForm.addEventListener('submit', (event) => {
    event.preventDefault();
    const message = els.chatInput.value.trim();
    if (!message) return;
    els.chatInput.value = '';
    sendChat(message);
  });
  refreshData().catch((error) => addBubble(`Gagal memuat data: ${error.message}`, 'bot'));
  setInterval(() => refreshData().catch(console.error), 10000);
});

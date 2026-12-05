const form = document.getElementById('analysis-form');
const button = document.getElementById('run-button');
const fileInput = document.getElementById('csv-file');
const datasetSelect = document.getElementById('dataset-select');
const toast = document.getElementById('toast');
const navItems = [...document.querySelectorAll('.side-nav .nav-item')];
let toastTimer;
let lastAnalysis = null;

document.getElementById('today-date').textContent = new Intl.DateTimeFormat('id-ID', {
  day: '2-digit', month: 'short', year: 'numeric'
}).format(new Date());

fileInput.addEventListener('change', () => {
  const file = fileInput.files[0];
  document.getElementById('upload-name').textContent = file ? file.name : 'Pilih file CSV';
  datasetSelect.disabled = Boolean(file);
});

document.getElementById('toast-close').addEventListener('click', hideToast);

navItems.forEach((item) => item.addEventListener('click', (event) => {
  event.preventDefault();
  showView(item.dataset.view);
}));

document.querySelector('.anomaly-run-link').addEventListener('click', (event) => {
  event.preventDefault();
  showView('analysis');
  document.getElementById('analysis').scrollIntoView({ behavior: 'smooth', block: 'start' });
});

function showView(view) {
  const anomalies = view === 'anomalies';
  document.getElementById('overview-view').classList.toggle('hidden', anomalies);
  document.getElementById('anomalies-view').classList.toggle('hidden', !anomalies);
  document.getElementById('breadcrumb-title').textContent = anomalies ? 'Deteksi anomali' : (view === 'analysis' ? 'Analisis trafik' : 'Traffic overview');
  navItems.forEach((item) => {
    const active = item.dataset.view === (anomalies ? 'anomalies' : (view === 'analysis' ? 'analysis' : 'overview'));
    item.classList.toggle('active', active);
    const pip = item.querySelector('.nav-pip');
    if (pip) pip.remove();
    if (active) item.insertAdjacentHTML('beforeend', '<span class="nav-pip"></span>');
  });
  if (view === 'analysis') {
    document.getElementById('analysis').scrollIntoView({ behavior: 'smooth', block: 'start' });
  } else {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
}

function showToast(message) {
  document.getElementById('toast-message').textContent = message;
  toast.classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(hideToast, 6500);
}
function hideToast() { toast.classList.remove('visible'); }
function number(value) { return Number(value || 0).toLocaleString('id-ID'); }
function seconds(value) { return `${Number(value || 0).toFixed(4)} s`; }

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const data = new FormData(form);
  if (!fileInput.files.length) data.delete('file');
  button.disabled = true;
  button.innerHTML = '<span class="button-icon spinner">◌</span><span>Menganalisis trafik…</span>';
  button.classList.add('loading');
  hideToast();
  try {
    const response = await fetch('/api/analyze', { method: 'POST', body: data });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Analisis gagal dijalankan.');
    lastAnalysis = result;
    renderResults(result);
  } catch (error) {
    showToast(error.message || 'Tidak dapat terhubung ke server analisis.');
  } finally {
    button.disabled = false;
    button.innerHTML = '<span class="button-icon">▶</span><span>Jalankan analisis</span><span class="button-arrow">↗</span>';
    button.classList.remove('loading');
  }
});

function renderResults(data) {
  document.getElementById('empty-state').classList.add('hidden');
  document.getElementById('results').classList.remove('hidden');
  const completedAt = new Intl.DateTimeFormat('id-ID', { hour: '2-digit', minute: '2-digit' }).format(new Date());
  document.getElementById('result-dataset').textContent = data.dataset.toUpperCase();
  document.getElementById('result-time').textContent = `SELESAI · ${completedAt}`;
  document.getElementById('metric-records').textContent = number(data.total_records);
  document.getElementById('metric-ips').textContent = number(data.unique_ips);
  document.getElementById('metric-unique-ports').textContent = number(data.unique_ports);
  document.getElementById('metric-speedup').textContent = Number(data.speedup).toFixed(2);
  document.getElementById('metric-worker-note').textContent = `Dengan ${data.workers} workers`;
  document.getElementById('perf-speedup').innerHTML = `${Number(data.speedup).toFixed(2)}<small>×</small>`;
  document.getElementById('time-seq').textContent = seconds(data.sequential_seconds);
  document.getElementById('time-par').textContent = seconds(data.parallel_seconds);
  document.getElementById('parallel-worker-label').textContent = `${data.workers} workers`;
  const maxTime = Math.max(data.sequential_seconds, data.parallel_seconds, 0.0001);
  document.getElementById('seq-track').style.width = `${Math.max(3, data.sequential_seconds / maxTime * 100)}%`;
  document.getElementById('par-track').style.width = `${Math.max(3, data.parallel_seconds / maxTime * 100)}%`;
  document.getElementById('validation-message').textContent = data.validation || 'Hasil sequential & parallel cocok';
  document.getElementById('unique-port-label').textContent = `${number(data.unique_ports)} port unik`;
  document.getElementById('anomaly-total').textContent = `${number(data.anomaly_count)} DETEKSI`;
  document.getElementById('excessive-count').textContent = `${number(data.anomaly_types.excessive_connection)} kejadian · threshold >30 koneksi`;
  document.getElementById('scan-count').textContent = `${number(data.anomaly_types.port_scan)} kejadian · threshold ≥20 port unik`;
  document.getElementById('anomaly-dataset').textContent = data.dataset.toUpperCase();
  document.getElementById('anomaly-time').textContent = `SELESAI · ${completedAt}`;
  document.getElementById('anomaly-empty').classList.add('hidden');
  document.getElementById('anomaly-card').classList.remove('hidden');
  renderPorts(data.top_ports);
  renderAnomalies(data.anomalies, data.anomalies_truncated);
  renderSources(data.top_ips);
  renderProtocols(data.protocols);
  document.getElementById('results-start').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function renderPorts(ports) {
  const container = document.getElementById('port-chart');
  container.replaceChildren();
  const max = Math.max(...ports.map((item) => item.count), 1);
  ports.forEach((item, index) => {
    const column = document.createElement('div');
    column.className = 'port-column';
    const count = document.createElement('span');
    count.className = 'bar-count';
    count.textContent = number(item.count);
    const bar = document.createElement('span');
    bar.className = 'bar';
    bar.style.height = `${Math.max(4, item.count / max * 100)}%`;
    if (index === 0) bar.style.background = 'linear-gradient(180deg,#91f0e2,#3bcbbf)';
    const label = document.createElement('span');
    label.className = 'port-name';
    label.textContent = item.port;
    column.append(count, bar, label);
    container.append(column);
  });
  if (!ports.length) container.innerHTML = '<span class="table-empty">Belum ada data port</span>';
}

function renderAnomalies(anomalies, truncated) {
  const body = document.getElementById('anomaly-rows');
  const empty = document.getElementById('no-anomalies');
  body.replaceChildren();
  empty.classList.toggle('hidden', anomalies.length > 0);
  anomalies.forEach((item) => {
    const row = document.createElement('tr');
    const ip = document.createElement('td');
    ip.className = 'ip-cell'; ip.textContent = item.src_ip;
    const typeCell = document.createElement('td');
    const pill = document.createElement('span');
    const scan = item.anomaly_type === 'port_scan';
    pill.className = `anomaly-pill ${scan ? 'scan' : 'excessive'}`;
    pill.textContent = scan ? 'Port scanning' : 'Excessive connection';
    typeCell.append(pill);
    const metric = document.createElement('td');
    metric.className = 'value-cell';
    metric.textContent = `${number(item.metric_value)} / ${number(item.threshold)}`;
    const window = document.createElement('td'); window.textContent = item.window_start;
    row.append(ip, typeCell, metric, window);
    body.append(row);
  });
  document.getElementById('anomaly-foot').textContent = truncated
    ? 'Menampilkan 100 deteksi pertama · aturan simulasi, bukan definisi universal serangan'
    : 'Aturan deteksi simulasi · bukan definisi universal serangan';
}

function renderSources(sources) {
  const list = document.getElementById('source-list');
  list.replaceChildren();
  const max = Math.max(...sources.map((item) => item.count), 1);
  sources.forEach((item) => {
    const row = document.createElement('div'); row.className = 'source-row';
    const ip = document.createElement('span'); ip.className = 'source-ip'; ip.textContent = item.ip;
    const track = document.createElement('span'); track.className = 'source-bar-track';
    const bar = document.createElement('span'); bar.className = 'source-bar'; bar.style.width = `${Math.max(2, item.count / max * 100)}%`; track.append(bar);
    const count = document.createElement('span'); count.className = 'source-count'; count.textContent = number(item.count);
    row.append(ip, track, count); list.append(row);
  });
}

function renderProtocols(protocols) {
  const list = document.getElementById('protocol-list'); list.replaceChildren();
  protocols.forEach((item) => {
    const chip = document.createElement('span'); chip.className = 'protocol-chip';
    const dot = document.createElement('i');
    const name = document.createElement('span'); name.textContent = item.name;
    const count = document.createElement('b'); count.textContent = number(item.count);
    chip.append(dot, name, count); list.append(chip);
  });
}

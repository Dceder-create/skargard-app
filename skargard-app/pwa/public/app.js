// ── Config ──────────────────────────────────────────────────────────────────
// Change this to your Railway backend URL once deployed
const API_BASE = window.location.hostname === 'localhost'
  ? 'http://localhost:8000'
  : '';  // same-origin when frontend + backend on same Railway app

// Default wind locations to show on the Wind tab
const WIND_LOCATIONS = [
  { name: 'Sandhamn',    key: 'sandhamn' },
  { name: 'Vaxholm',     key: 'vaxholm' },
  { name: 'Furusund',    key: 'furusund' },
  { name: 'Stockholm',   key: 'stockholm' },
  { name: 'Nynäshamn',   key: 'nynashamn' },
];

// ── State ────────────────────────────────────────────────────────────────────
let chatHistory = [];

// ── Tab switching ────────────────────────────────────────────────────────────
function switchTab(name) {
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === name));
  document.querySelectorAll('.tab-content').forEach(s => s.classList.toggle('active', s.id === `tab-${name}`));
  if (name === 'wind') loadAllWind();
}

// ── Chat ─────────────────────────────────────────────────────────────────────
function appendMessage(role, text) {
  const msgs = document.getElementById('messages');
  const el = document.createElement('div');
  el.className = `message ${role}`;
  el.innerHTML = `<div class="bubble">${escHtml(text)}</div>`;
  msgs.appendChild(el);
  msgs.scrollTop = msgs.scrollHeight;
  return el;
}

function showTyping() {
  const msgs = document.getElementById('messages');
  const el = document.createElement('div');
  el.className = 'message assistant';
  el.id = 'typing';
  el.innerHTML = `<div class="bubble"><div class="typing-indicator"><span></span><span></span><span></span></div></div>`;
  msgs.appendChild(el);
  msgs.scrollTop = msgs.scrollHeight;
}

function removeTyping() {
  const el = document.getElementById('typing');
  if (el) el.remove();
}

async function sendMessage() {
  const input = document.getElementById('user-input');
  const text = input.value.trim();
  if (!text) return;

  input.value = '';
  input.style.height = 'auto';
  appendMessage('user', text);
  showTyping();

  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, history: chatHistory }),
    });

    const data = await res.json();
    removeTyping();

    if (data.error) {
      appendMessage('assistant', `Fel: ${data.error}`);
    } else {
      appendMessage('assistant', data.reply);
      chatHistory = data.history;
    }
  } catch (e) {
    removeTyping();
    appendMessage('assistant', 'Kunde inte nå servern. Kontrollera din anslutning.');
  }
}

function sendQuick(text) {
  document.getElementById('user-input').value = text;
  sendMessage();
}

function handleKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 120) + 'px';
}

// ── Wind tab ─────────────────────────────────────────────────────────────────
function windColorClass(ms) {
  if (ms === null || ms === undefined) return '';
  if (ms < 3.4)  return 'calm';
  if (ms < 7.9)  return 'light';
  if (ms < 13.9) return 'fresh';
  if (ms < 20.8) return 'strong';
  return 'storm';
}

function dirArrow(deg) {
  // Arrow points in the direction wind is BLOWING TO (180° from origin)
  if (deg === null || deg === undefined) return '–';
  const arrows = ['↓','↙','←','↖','↑','↗','→','↘'];
  return arrows[Math.round(deg / 45) % 8];
}

function formatTime(isoStr) {
  if (!isoStr) return '';
  const d = new Date(isoStr);
  return d.toLocaleTimeString('sv-SE', { hour: '2-digit', minute: '2-digit' });
}

function renderWindCard(location, data) {
  if (data.error) {
    return `<div class="wind-card">
      <div class="wind-place">${location.name}</div>
      <div class="wind-time" style="color:var(--danger)">${data.error}</div>
    </div>`;
  }

  const ms = data.vind_ms;
  const colorClass = windColorClass(ms);
  const bft = data.vind_beaufort || '–';
  const bftShort = bft.split('–')[1]?.trim() || bft;

  return `<div class="wind-card">
    <div class="wind-card-header">
      <div>
        <div class="wind-place">${location.name}</div>
        <div class="wind-time">${formatTime(data.tid)}</div>
      </div>
      <div class="beaufort-badge">${bftShort}</div>
    </div>
    <div class="wind-metrics">
      <div class="metric">
        <div class="metric-value ${colorClass}">${ms ?? '–'}</div>
        <div class="metric-unit">m/s</div>
        <div class="metric-label">Vind</div>
      </div>
      <div class="metric">
        <div class="metric-value" style="color:var(--muted)">${data.byvind_ms ?? '–'}</div>
        <div class="metric-unit">m/s</div>
        <div class="metric-label">Byvind</div>
      </div>
      <div class="metric">
        <div class="metric-value wind-dir-arrow" style="display:inline-block; transform:rotate(${data.vindriktning_grader ?? 0}deg)">${data.vindriktning_grader !== null ? '↑' : '–'}</div>
        <div class="metric-unit">${data.vindriktning ?? '–'}</div>
        <div class="metric-label">Riktning</div>
      </div>
    </div>
  </div>`;
}

async function loadAllWind() {
  const container = document.getElementById('wind-cards');
  container.innerHTML = WIND_LOCATIONS.map(() =>
    `<div class="loading-row"></div>`
  ).join('');

  const results = await Promise.all(
    WIND_LOCATIONS.map(loc =>
      fetch(`${API_BASE}/api/wind?location=${loc.key}`)
        .then(r => r.json())
        .catch(() => ({ error: 'Nätverksfel' }))
    )
  );

  container.innerHTML = results
    .map((data, i) => renderWindCard(WIND_LOCATIONS[i], data))
    .join('');
}

// ── Harbour tab ───────────────────────────────────────────────────────────────
async function searchHarbours() {
  const input = document.getElementById('harbour-input');
  const query = input.value.trim();
  if (!query) return;

  const container = document.getElementById('harbour-results');
  container.innerHTML = `<div class="loading-row"></div><div class="loading-row" style="opacity:.5"></div>`;

  try {
    const res = await fetch(`${API_BASE}/api/harbours?query=${encodeURIComponent(query)}`);
    const data = await res.json();

    if (!data.hamnar || data.hamnar.length === 0) {
      container.innerHTML = `<div class="empty-state"><div class="empty-icon">⚓</div>Inga hamnar hittades för "${query}"</div>`;
      return;
    }

    container.innerHTML = data.hamnar.map(h => `
      <div class="harbour-card" onclick="openHarbour('${escAttr(h.url)}', '${escAttr(h.namn)}')">
        <div>
          <div class="harbour-name">${escHtml(h.namn)}</div>
          <div class="harbour-url">${escHtml(h.url.replace('https://www.dockspot.se', ''))}</div>
        </div>
        <div class="harbour-arrow">›</div>
      </div>
    `).join('');
  } catch (e) {
    container.innerHTML = `<div class="empty-state"><div class="empty-icon">📡</div>Kunde inte nå servern</div>`;
  }
}

async function openHarbour(url, name) {
  // Switch to chat and ask the agent about this harbour
  switchTab('chat');
  document.getElementById('user-input').value = `Kolla tillgänglighet för ${name}: ${url}`;
  sendMessage();
}

// ── Utils ─────────────────────────────────────────────────────────────────────
function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/\n/g, '<br>');
}

function escAttr(str) {
  return String(str).replace(/'/g, "\\'");
}

// ── Init ──────────────────────────────────────────────────────────────────────
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js').catch(() => {});
}

// Welcome message
window.addEventListener('DOMContentLoaded', () => {
  appendMessage('assistant',
    'Hej! Jag är din skärgårdsassistent. Fråga mig om vind, hamnar eller båtliv i Stockholms skärgård.'
  );
});

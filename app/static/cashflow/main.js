import { $, euro, esc, kpi, animateMoney, drawChart } from '../engine/ui.js';
let transactions = null, revision = 0, result = null;
$('#app').innerHTML = `<div class="shell"><header class="topbar"><div class="brand"><span class="mark"><i></i><i></i><i></i></span><span>APP STUDIO <small> / BUILD. SHOW. SHARE.</small></span></div><div class="studio-actions"><span class="pill"><span class="dot"></span> LOCAL MODEL · V01</span><button id="studio-toggle" aria-pressed="false">Studio mode</button><button id="fullscreen" hidden>Full screen</button></div></header><div class="hero"><div><div class="eyebrow accent">01 / TREASURY &amp; WORKING CAPITAL</div><h1>Cash Flow<br class="mobile-break"> Intelligence<span>.</span></h1><p>Understand liquidity before a delayed receipt becomes a funding problem.</p></div><div class="hero-right"><span class="tag" id="dataset-tag">SYNTHETIC DATA</span><span class="muted">30-day rolling scenario</span></div></div><nav class="nav" aria-label="Dashboard navigation"><a href="#overview">Overview</a><a href="#ledger">Transaction ledger</a><a href="#data">Data &amp; settings</a></nav><section id="overview"><div class="section-head"><span>LIQUIDITY OVERVIEW</span><span id="status" class="risk" role="status">Calculating</span></div><div class="kpis">${kpi('Opening cash', 'opening', 'Day 0 balance')}${kpi('Minimum cash', 'minimum', 'Lowest daily close')}${kpi('Funding gap', 'gap', 'Peak cash shortfall')}${kpi('Day 30 cash', 'closing', 'End-of-horizon balance')}</div><div class="panel chart-panel"><div class="chart-head"><div><div class="eyebrow">CASH POSITION / EUR</div><h2>30-day liquidity forecast</h2></div><div class="legend"><span><i class="dash"></i> Baseline</span><span><i></i> Scenario</span></div></div><div id="chart" class="chart"></div><div class="chart-foot"><span>Daily closing cash · Calendar days from opening</span><span id="low-note">—</span></div></div><div class="analysis-grid"><section class="panel controls"><div class="section-head"><span>SCENARIO LAB</span><button id="reset" class="quiet">Reset ↺</button></div><div class="control-label"><label for="delay">Customer payment delay</label><output id="delay-out">0 days</output></div><input id="delay" aria-label="Customer payment delay" type="range" min="0" max="21" value="0"><div class="range-label"><span>On time</span><span>21 days late</span></div><div id="target-note" class="muted target">—</div><div class="expense-row"><label>Unexpected expense (€)<input id="expense" type="number" min="0" max="200000" step="0.01" value="0"></label><label>On day<input id="expense-day" type="number" min="1" max="30" step="1" value="12"></label></div><div class="preset"><button id="stress">12-day stress test</button><button id="extra">+ €10k expense</button></div><div id="error" role="alert" hidden></div></section><section class="panel insight"><div class="eyebrow accent">MODEL INTERPRETATION</div><h2 id="insight-title">—</h2><p id="insight-text">—</p><div class="insight-stats"><div><span>Days below zero</span><strong id="negative">—</strong></div><div><span>Expected receipts</span><strong id="receipts">—</strong></div><div><span>Commitments</span><strong id="commitments">—</strong></div></div><div id="deferred" class="muted"></div></section></div></section><section id="ledger" class="panel ledger"><div class="chart-head"><div><div class="eyebrow">TRANSACTION-LEVEL EVIDENCE</div><h2>Scheduled cash movements</h2></div><span class="muted" id="ledger-count"></span></div><div class="table-wrap"><table><thead><tr><th>Transaction</th><th>Original day</th><th>Scenario day</th><th>Cash movement</th></tr></thead><tbody id="rows"></tbody></table></div></section><section id="data" class="panel data"><div><div class="eyebrow">DATA &amp; SETTINGS</div><h2>Import your own scenario</h2><p class="muted">Local CSV or XLSX · 500 rows maximum · one delayable receipt. Imported data are not sent to an external service.</p></div><div class="data-actions"><label>Opening balance (€)<input id="opening-input" type="number" min="0" max="100000000" step="0.01" value="85000"></label><label class="file-button">Import dataset<input id="file" type="file" accept=".csv,.xlsx"></label><button id="restore" class="quiet">Restore synthetic</button><a href="/api/sample/csv">CSV template</a><a href="/api/sample/xlsx">Excel template</a></div><div id="import-note" role="status"></div></section><footer><span>BUILD. SHOW. SHARE. / FINANCIAL INTELLIGENCE</span><span>Illustrative forecast · not financial advice · daily close, not intraday</span></footer></div>`;
const input = (id) => $('#' + id);
function number(id, min, max, integer = false) { const v = input(id).value, n = Number(v); if (!v.trim() || !Number.isFinite(n) || n < min || n > max || (integer ? !Number.isInteger(n) : !/^\d+(\.\d{1,2})?$/.test(v)))
    throw Error(`Enter a valid ${id.replaceAll('-', ' ')} between ${min} and ${max}.`); return n; }
function importNote(message, success) { const e = $('#import-note'); e.textContent = message; e.className = success ? 'import-success' : 'import-error'; }
function studio(on) { document.body.classList.toggle('studio', on); $('#studio-toggle').textContent = on ? 'Exit studio' : 'Studio mode'; $('#studio-toggle').setAttribute('aria-pressed', String(on)); $('#fullscreen').hidden = !on || !document.fullscreenEnabled; window.scrollTo({ top: 0, behavior: 'instant' }); if (!on && document.fullscreenElement)
    void document.exitFullscreen().catch(() => { }); }
$('#studio-toggle').onclick = () => studio(!document.body.classList.contains('studio'));
$('#fullscreen').onclick = async () => { try {
    if (document.fullscreenElement)
        await document.exitFullscreen();
    else
        await document.documentElement.requestFullscreen();
}
catch {
    $('#fullscreen').textContent = 'Full screen unavailable';
} };
document.addEventListener('fullscreenchange', () => { $('#fullscreen').textContent = document.fullscreenElement ? 'Exit full screen' : 'Full screen'; });
function error(s) { const e = $('#error'); e.textContent = s; e.hidden = !s; }
async function update() { const id = ++revision; try {
    const delay = number('delay', 0, 21, true), expense = number('expense', 0, 200000), expense_day = number('expense-day', 1, 30, true), opening = number('opening-input', 0, 100000000);
    $('#delay-out').textContent = `${delay} ${delay === 1 ? 'day' : 'days'}`;
    const res = await fetch('/api/forecast', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ delay, expense: expense.toFixed(2), expense_day, opening: opening.toFixed(2), transactions }) });
    if (!res.ok)
        throw Error('Scenario rejected by calculation engine. Check input values.');
    const data = await res.json();
    if (id !== revision)
        return;
    error('');
    result = data;
    render(data);
}
catch (e) {
    if (id === revision) {
        error(e.message + ' Last valid forecast retained.');
        $('#status').textContent = 'INPUT ERROR · STALE';
        $('#status').className = 'risk warn';
    }
} }
function render(d) { const a = d.active, b = d.baseline, g = Number(a.funding_gap), min = Number(a.minimum); animateMoney('opening', Number(d.opening)); animateMoney('minimum', min); animateMoney('gap', g); animateMoney('closing', Number(a.closing)); $('#minimum').classList.toggle('danger', min < 0); $('#gap').classList.toggle('danger', g > 0); $('#minimum-detail').textContent = `Day ${a.minimum_day} · baseline ${euro(b.minimum)}`; $('#gap-detail').textContent = g ? 'Additional liquidity needed' : 'No shortfall in model'; $('#closing-detail').textContent = `Baseline ${euro(b.closing)}`; $('#status').textContent = g ? '● FUNDING GAP' : '● CASH POSITIVE'; $('#status').className = 'risk ' + (g ? 'warn' : 'good'); drawChart($('#chart'), b.points, a.points, a.minimum_day); $('#low-note').textContent = `Low point · Day ${a.minimum_day} / ${euro(a.minimum)}`; $('#target-note').textContent = `${euro(d.target.amount)} receipt · Day ${d.target.day} → Day ${d.target.day + d.delay}`; $('#insight-title').textContent = g ? `${euro(g)} liquidity at risk` : 'Positive liquidity throughout'; $('#insight-text').textContent = g ? `Cash first falls below zero on day ${a.first_negative}. The peak shortfall occurs on day ${a.minimum_day}. Consider earlier collections, rescheduling payments or a committed facility.` : `The forecast remains at or above zero, with a minimum of ${euro(a.minimum)}. Test a delayed customer payment to see the effect on available cash.`; $('#negative').textContent = String(a.negative_days); $('#receipts').textContent = euro(a.receipts); $('#commitments').textContent = euro(a.commitments); $('#deferred').textContent = Number(a.deferred_receipts) ? `${euro(a.deferred_receipts)} of receipts fall beyond day 30.` : 'No financing, interest or intraday timing assumed.'; $('#ledger-count').textContent = `${a.ledger.length} movements`; $('#rows').innerHTML = a.ledger.map(t => `<tr><td>${esc(t.description)}${t.delayable ? ' <span class="tiny-tag">DELAYABLE</span>' : ''}</td><td>${t.original_day}</td><td>${t.day}${t.day > 30 ? ' (outside)' : ''}</td><td class="${Number(t.amount) < 0 ? 'outflow' : 'accent'}">${euro(t.amount)}</td></tr>`).join(''); document.body.dataset.ready = 'true'; document.body.dataset.gap = String(g); }
for (const id of ['delay', 'expense', 'expense-day', 'opening-input'])
    input(id).addEventListener('input', () => void update());
$('#reset').onclick = () => { input('delay').value = '0'; input('expense').value = '0'; input('expense-day').value = '12'; void update(); };
$('#stress').onclick = () => { input('delay').value = '12'; input('expense').value = '0'; void update(); };
$('#extra').onclick = () => { input('expense').value = '10000'; void update(); };
input('file').onchange = async () => { const f = input('file').files?.[0]; if (!f)
    return; const fd = new FormData(); fd.append('file', f); try {
    const r = await fetch('/api/import', { method: 'POST', body: fd });
    const data = await r.json();
    if (!r.ok)
        throw Error(typeof data.detail === 'string' ? data.detail : 'Invalid dataset');
    transactions = data.transactions;
    $('#dataset-tag').textContent = 'USER IMPORT · LOCAL';
    importNote(`Imported ${transactions.length} transactions from ${f.name}. Current scenario assumptions retained.`, true);
    void update();
}
catch (e) {
    importNote(e.message + ' Previous dataset retained.', false);
}
finally {
    input('file').value = '';
} };
$('#restore').onclick = () => { transactions = null; input('opening-input').value = '85000'; $('#dataset-tag').textContent = 'SYNTHETIC DATA'; importNote('Synthetic dataset restored. Scenario reset to baseline.', true); $('#reset').click(); };
void update();

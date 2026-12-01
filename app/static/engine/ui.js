// Reusable DOM, KPI, chart and formatting primitives; no external browser dependencies.
export const $ = (s) => document.querySelector(s);
export const euro = (n) => new Intl.NumberFormat('en-IE', { style: 'currency', currency: 'EUR', maximumFractionDigits: 2, minimumFractionDigits: Number(n) % 1 ? 2 : 0 }).format(Number(n));
export const esc = (s) => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function kpi(label, id, detail) { return `<article class="panel kpi"><div class="eyebrow">${label}</div><div class="metric" id="${id}">—</div><div class="muted" id="${id}-detail">${detail}</div></article>`; }
const animations = new Map();
export function animateMoney(id, value) { const e = $('#' + id), start = Number(e.dataset.current ?? value), t = performance.now(); e.dataset.value = String(value); if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const old = animations.get(id);
    if (old)
        cancelAnimationFrame(old);
    e.dataset.current = String(value);
    e.textContent = euro(value);
    return;
} const old = animations.get(id); if (old)
    cancelAnimationFrame(old); const f = (now) => { const p = Math.min((now - t) / 360, 1); const current = Math.round((start + (value - start) * (1 - Math.pow(1 - p, 3))) * 100) / 100; e.dataset.current = String(current); e.textContent = euro(current); if (p < 1)
    animations.set(id, requestAnimationFrame(f)); }; animations.set(id, requestAnimationFrame(f)); }
export function drawChart(host, base, active, minDay) {
    const W = 900, H = 310, L = 73, R = 25, T = 20, B = 42, w = W - L - R, h = H - T - B;
    const vals = [...base, ...active].map(p => Number(p.balance));
    const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals), span = Math.max(hi - lo, 1), power = 10 ** Math.floor(Math.log10(span / 5)), step = [1, 2, 5, 10].map(n => n * power).find(n => n >= span / 5) ?? 10 * power;
    const min = Math.floor(lo / step) * step, max = Math.max(min + step, Math.ceil(hi / step) * step), x = (d) => L + d / 30 * w, y = (v) => T + (max - v) / (max - min) * h;
    const path = (a) => a.map((p, i) => i ? `H${x(p.day)} V${y(Number(p.balance))}` : `M${x(p.day)} ${y(Number(p.balance))}`).join(' ');
    const a = path(active), b = path(base), low = active[minDay], zero = y(0), same = active.every((p, i) => Number(p.balance) === Number(base[i].balance));
    let grid = '';
    for (let v = min; v <= max + step / 10; v += step) {
        grid += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="${v === 0 ? 'zero' : 'gridline'}"/><text x="${L - 12}" y="${y(v) + 4}" text-anchor="end">${Math.abs(v) >= 1000 ? (v / 1000) + 'k' : v}</text>`;
    }
    for (const d of [0, 5, 10, 15, 20, 25, 30])
        grid += `<text x="${x(d)}" y="${H - 12}" text-anchor="middle">${d === 0 ? 'Open' : d}</text>`;
    host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Daily closing cash forecast in euro, baseline and selected scenario"><defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#5ce1c5" stop-opacity=".19"/><stop offset="1" stop-color="#5ce1c5" stop-opacity=".01"/></linearGradient><clipPath id="plot"><rect x="${L}" y="${T}" width="${w}" height="${h}"/></clipPath><clipPath id="negative-clip"><rect x="${L}" y="${zero}" width="${w}" height="${Math.max(0, T + h - zero)}"/></clipPath></defs>${grid}<rect x="${L}" y="${zero}" width="${w}" height="${Math.max(0, T + h - zero)}" fill="#f47e87" opacity=".055"/><g clip-path="url(#plot)"><path d="${a} L${x(30)} ${zero} L${x(0)} ${zero} Z" fill="url(#area)"/><path d="${a} L${x(30)} ${zero} L${x(0)} ${zero} Z" fill="#f47e87" opacity=".20" clip-path="url(#negative-clip)"/>${same ? '' : `<path d="${b}" class="baseline"/>`}<path d="${a}" class="scenario"/><path d="${a}" class="negative-line" clip-path="url(#negative-clip)"/></g><line x1="${x(minDay)}" x2="${x(minDay)}" y1="${T}" y2="${T + h}" stroke="#91a9b6" stroke-dasharray="3 6" opacity=".45"/><circle cx="${x(minDay)}" cy="${y(Number(low.balance))}" r="6" fill="${Number(low.balance) < 0 ? '#ff8792' : '#65e6c8'}" stroke="#111c29" stroke-width="3"/><rect id="chart-hit" x="${L}" y="${T}" width="${w}" height="${h}" fill="transparent"/></svg><div class="chart-tip" hidden></div>`;
    const hit = host.querySelector('#chart-hit'), tip = host.querySelector('.chart-tip');
    hit.addEventListener('pointermove', (event) => { const e = event, r = hit.getBoundingClientRect(), d = Math.min(30, Math.max(0, Math.round((e.clientX - r.left) / r.width * 30))); tip.hidden = false; tip.textContent = `${d ? 'Day ' + d : 'Opening'} · Baseline ${euro(base[d].balance)} · Scenario ${euro(active[d].balance)}`; });
    hit.addEventListener('pointerleave', () => tip.hidden = true);
}

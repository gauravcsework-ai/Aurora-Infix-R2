/* =====================================================================
   BACKEND INTEGRATION  (connected to app.py -> main.py)
   AuroraBackend.process(text) sends the spoken/typed text to  POST /process
   and resolves to { reply: "text Aurora speaks" }.
   - app.py answers { success, result: { success, message, state?, data? } }
   - "message" is spoken/shown; "data" (a table) is saved for the Tables page
   - after a finished action (no state, no data) the dashboard on this page is
     updated by the local engine (mirrorLocal) because the backend sends no totals
   Set AuroraBackend.process = null to go back to the local demo engine.
   ===================================================================== */
window.AuroraBackend = {
    url: 'http://127.0.0.1:5000/process',
    mirrorLocal: true,
    process: async function (text) {
        const res = await fetch(AuroraBackend.url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            // speak:false -> the browser already speaks the reply
            body: JSON.stringify({ transcript: text, speak: false })
        });
        let body = null;
        try {
            body = await res.json();
        }
        catch (e) {
        }
        if (!res.ok || !body) {
            return { reply: 'The server had a problem' + (body && body.error ? ': ' + body.error : '') + '.' };
        }
        const r = body.result;
        if (!r) {
            return { reply: 'Sorry, I did not get an answer. Please say it again.' };
        }
        let reply = r.message || (r.success ? 'Done.' : 'Sorry, that did not work.');
        if (r.data) {
            const n = Array.isArray(r.data) ? r.data.length : 1;
            try {
                sessionStorage.setItem('aurora.lastResult', JSON.stringify({ title: reply, data: r.data }));
            }
            catch (e) {
            }
            reply += ' ' + n + (n === 1 ? ' row' : ' rows') + ' are ready on the Tables page.';
        }
        const finished = r.success && !r.state && !r.data;
        if (finished && AuroraBackend.mirrorLocal && typeof demoProcess === 'function') {
            try {
                demoProcess(text); // updates S (sales, stock, credit, log) for the dashboard
                S.tomorrowOverride = null;
            }
            catch (e) {
            }
        }
        return { reply: reply };
    },
    generateBill: null // optional: async (text, settings) => ({ "Bill no": "A-101", Total: 300 })
};

/* ===== Welcome screen: simple and friendly, with a greeting in many Indian languages ===== */
(function () {
    const b = document.getElementById('boot');
    if (!b)
        return;
    const g = id => document.getElementById(id);
    const fill = g('wFill');
    const msg = g('wMsg');
    const hello = g('wHello');
    const lang = g('wLang');
    const go = g('wGo');
    const G = [['Welcome', 'en', 'English'], ['स्वागत है', 'hi', 'Hindi'], ['ସ୍ୱାଗତ', 'or', 'Odia'], ['স্বাগতম', 'bn', 'Bengali'], ['வரவேற்கிறோம்', 'ta', 'Tamil'], ['స్వాగతం', 'te', 'Telugu'],
        ['ಸ್ವಾಗತ', 'kn', 'Kannada'], ['സ്വാഗതം', 'ml', 'Malayalam'], ['સ્વાગત છે', 'gu', 'Gujarati'], ['ਜੀ ਆਇਆਂ ਨੂੰ', 'pa', 'Punjabi'], ['स्वागत आहे', 'mr', 'Marathi'], ['Welcome', 'en', 'English']];
    const reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    const DUR = reduce ? 1200 : 4800;
    let t0 = 0;
    let done = false;
    let gi = 0;
    document.body.classList.add('booting');
    function finish() {
        if (done)
            return;
        done = true;
        document.body.classList.remove('booting');
        b.classList.add('done');
        setTimeout(() => b.remove(), reduce ? 450 : 700);
    }
    function show(i) {
        gi = i;
        const x = G[i];
        hello.textContent = x[0];
        hello.lang = x[1];
        lang.textContent = x[2];
        hello.classList.remove('pop');
        void hello.offsetWidth;
        hello.classList.add('pop');
    }
    function tick(ts) {
        if (done)
            return;
        if (!t0)
            t0 = ts;
        const p = Math.min(1, (ts - t0) / DUR);
        fill.style.width = (p * 100) + '%';
        if (!reduce) {
            const i = Math.min(G.length - 1, Math.floor(p * G.length));
            if (i !== gi)
                show(i);
        }
        msg.textContent = p < .4 ? 'Getting ready…' : p < .8 ? 'Setting up your books…' : p < 1 ? 'Almost ready…' : 'All set. Let’s begin!';
        if (p < 1)
            requestAnimationFrame(tick);
        else {
            b.classList.add('ready');
            go.textContent = 'Let’s start';
            setTimeout(finish, 1100);
        }
    }
    requestAnimationFrame(tick);
    b.addEventListener('click', finish);
    addEventListener('keydown', ev => {
        if (!done && (ev.key === 'Escape' || ev.key === 'Enter' || ev.code === 'Space')) {
            ev.preventDefault();
            ev.stopPropagation();
            finish();
        }
    }, true);
    setTimeout(finish, 12000); // safety net
})();
const S = { inv: { rice: { q: 40, unit: 'kg', cost: 40, min: 15, daily: 8, sold: 0 }, sugar: { q: 25, unit: 'kg', cost: 38, min: 10, daily: 5, sold: 0 }, oil: { q: 12, unit: 'litres', cost: 120, min: 5, daily: 3, sold: 0 }, biscuits: { q: 30, unit: 'packets', cost: 18, min: 10, daily: 6, sold: 0 } }, cust: { Ravi: 150, Meena: 0 }, sales: 0, buy: 0, exp: 0, profit: 0, log: [] };

/* shop settings (saved in this browser; the backend can read window.AuroraSettings) */
const CFG = Object.assign({ shop: '', gst: '', lang: 'en-IN', rate: 1, voice: true, credit: 0, big: false }, (() => {
    try {
        return JSON.parse(localStorage.getItem('aurora.settings')) || {};
    }
    catch (e) {
        return {};
    }
})());
window.AuroraSettings = CFG;
const S0 = JSON.stringify(S); // S0 = starting data for "Clear all entries"; hist = snapshots for "Undo last entry"
const hist = [];
const $ = id => document.getElementById(id);
const money = n => '₹' + Math.round(n).toLocaleString('en-IN');
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const U = 'kg|kgs|kilo|kilos|packets?|pieces?|litres?|liters?|dozen|units?|bottles?|bags?';
const N = '(\\d+(?:\\.\\d+)?)';
const R = '(?:rs\\.?|rupees?|₹)?\\s*';
const days = i => i.q / Math.max(.1, i.daily * .7 + i.sold * .3);
const find = t => Object.keys(S.inv).find(k => t.includes(k));

/* ---- local demo engine (mock of the backend) ---- */
function demoProcess(raw) {
    const t = raw.toLowerCase().replace(/,/g, ' ');
    const amt = (t.match(new RegExp('(?:for|at|worth)\\s*' + R + N)) || [])[1];
    let m;
    if (m = t.match(new RegExp('(?:sold|sell)\\s+' + N + '\\s*(' + U + ')?\\s*(?:of\\s+)?([a-z]+)(?:\\s+to\\s+([a-z]+))?'))) {
        const it = find(t) || m[3];
        const i = S.inv[it];
        const q = +m[1];
        if (!i)
            return 'I don’t have ' + it + ' yet. Tell me when you buy it.';
        if (q > i.q)
            return 'You only have ' + i.q + ' ' + i.unit + ' of ' + it + '.';
        const tot = amt ? +amt : q * i.cost * 1.2;
        const cu = m[4] && !/for|at|he|she|on|and/.test(m[4]) ? cap(m[4]) : null;
        let paid = /credit|udhar|pending|later/.test(t) ? 0 : tot;
        const pm = t.match(new RegExp('(?:paid|gave)\\s*' + R + N));
        if (pm)
            paid = Math.min(+pm[1], tot);
        i.q -= q;
        i.sold += q;
        const g = tot - q * i.cost;
        S.sales += tot;
        S.profit += g;
        let r = 'Sale saved. ' + q + ' ' + i.unit + ' ' + it + ' for ' + money(tot) + ', profit ' + money(g) + '.';
        const lim = () => CFG.credit > 0 && cu && S.cust[cu] > CFG.credit;
        if (tot > paid && cu) {
            S.cust[cu] = (S.cust[cu] || 0) + tot - paid;
            r += ' ' + cu + ' now owes ' + money(S.cust[cu]) + '.';
            if (lim())
                r += ' Warning, that is over the ' + money(CFG.credit) + ' credit limit.';
        }
        S.log.unshift(['Sale', q + ' ' + i.unit + ' ' + it + (cu ? ' → ' + cu : ''), money(tot)]);
        if (i.q <= i.min)
            r += ' Warning, ' + it + ' is running low.';
        return r;
    }
    if (m = t.match(new RegExp('(?:bought|purchased)\\s+' + N + '\\s*(' + U + ')?\\s*(?:of\\s+)?([a-z]+)'))) {
        const it = find(t) || m[3];
        const q = +m[1];
        if (!amt)
            return 'How much did you pay?';
        let i = S.inv[it];
        if (!i)
            i = S.inv[it] = { q: 0, unit: 'units', cost: amt / q, min: Math.ceil(q / 3), daily: Math.max(1, q / 7), sold: 0 };
        i.q += q;
        S.buy += +amt;
        S.log.unshift(['Purchase', q + ' ' + i.unit + ' ' + it, money(amt)]);
        return 'Purchase saved. ' + it + ' stock is now ' + i.q + ' ' + i.unit + '.';
    }
    if (m = t.match(new RegExp('(?:spent|paid|expense)\\s*' + R + N + '\\s*(?:on|for)?\\s*([a-z ]*)')) && !/ paid\s*\d+$/.test(t) && !Object.keys(S.cust).some(c => t.startsWith(c.toLowerCase()))) {
        S.exp += +m[1];
        S.profit -= +m[1];
        S.log.unshift(['Expense', m[2].trim() || 'general', money(m[1])]);
        return 'Expense saved. Profit today is ' + money(S.profit) + '.';
    }
    for (const c in S.cust) {
        if (t.includes(c.toLowerCase()) && (m = t.match(new RegExp(N)))) {
            const d = Math.min(+m[1], S.cust[c]);
            S.cust[c] -= d;
            S.log.unshift(['Payment', c + ' paid back', money(d)]);
            return c + ' paid ' + money(d) + '. Balance ' + money(S.cust[c]) + '.';
        }
    }
    if (/profit/.test(t))
        return 'Sales ' + money(S.sales) + ', expenses ' + money(S.exp) + ', profit ' + money(S.profit) + '.';
    if (/tomorrow|plan|suggest|stock|short/.test(t))
        return tomorrow().slice(0, 3).join(' ');
    return 'Sorry, I didn’t catch that. Say a sale, purchase, expense, or ask for tomorrow’s plan.';
}

function tomorrow() {
    const o = [];
    for (const [k, i] of Object.entries(S.inv)) {
        const need = Math.ceil(i.daily * 7 - i.q);
        if (i.q <= i.min)
            o.push(['u', 'Order ' + need + ' ' + i.unit + ' of ' + k + ' now. Only ' + (+i.q.toFixed(1)) + ' left.']);
        else if (days(i) <= 3)
            o.push(['', 'Predicted shortage: ' + k + ' lasts ~' + Math.max(1, Math.floor(days(i))) + ' day(s). Order ' + need + ' ' + i.unit + '.']);
    }
    Object.entries(S.cust).filter(e => e[1] > 0).forEach(e => o.push(['', 'Collect ' + money(e[1]) + ' from ' + e[0] + '.']));
    const b = Object.entries(S.inv).sort((a, c) => c[1].sold - a[1].sold)[0];
    if (b[1].sold > 0)
        o.push(['', 'Best seller today: ' + b[0] + '. Keep it in front.']);
    return o.length ? o.map(x => x[1]) : ['All good. Stock and credit are healthy.'];
}

function tomorrowRich() {
    const o = [];
    for (const [k, i] of Object.entries(S.inv)) {
        const n = Math.ceil(i.daily * 7 - i.q);
        if (i.q <= i.min)
            o.push(['u', 'Order ' + n + ' ' + i.unit + ' of ' + k + ' now. Only ' + (+i.q.toFixed(1)) + ' left.']);
        else if (days(i) <= 3)
            o.push(['', 'Predicted shortage: ' + k + ' lasts ~' + Math.max(1, Math.floor(days(i))) + ' day(s). Order ' + n + ' ' + i.unit + '.']);
    }
    Object.entries(S.cust).filter(e => e[1] > 0).forEach(e => o.push(['', 'Collect ' + money(e[1]) + ' from ' + e[0] + '.']));
    return o.length ? o : [['', 'All good. Stock and credit are healthy.']];
}

/* ---- rendering ---- */
function render() {
    const set = (id, v) => {
        const e = $(id);
        if (e.textContent !== v) {
            e.textContent = v;
            e.classList.remove('flash');
            void e.offsetWidth;
            e.classList.add('flash');
        }
    };
    set('sSales', money(S.sales));
    set('sBuy', money(S.buy));
    set('sExp', money(S.exp));
    set('sProfit', money(S.profit));
    $('sProfit').style.color = S.profit < 0 ? 'var(--bad)' : 'var(--ok)';
    $('inv').innerHTML = Object.entries(S.inv).map(([k, i]) => {
        const p = Math.min(100, i.q / (i.daily * 7) * 100);
        const c = i.q <= i.min ? 'crit' : days(i) <= 3 ? 'low' : '';
        return `<div class="item"><div class="t"><span>${cap(k)}</span><span>${+i.q.toFixed(1)} ${i.unit}</span></div><div class="bar"><i class="${c}" style="width:${p}%"></i></div></div>`;
    }).join('');
    $('cust').innerHTML = Object.entries(S.cust).map(([n, v]) => `<div class="row"><span>${n}</span><b style="color:${v > 0 ? 'var(--warn)' : 'var(--ok)'}">${v > 0 ? money(v) : 'Clear'}</b></div>`).join('');
    $('tom').innerHTML = (S.tomorrowOverride || tomorrowRich()).map(x => `<li class="${x[0]}">${x[1]}</li>`).join('');
    $('log').innerHTML = S.log.length ? '<table>' + S.log.slice(0, 8).map(l => `<tr><td><span class="tag" style="color:${l[0] === 'Sale' ? 'var(--ok)' : l[0] === 'Purchase' ? 'var(--cy)' : l[0] === 'Expense' ? 'var(--mg)' : 'var(--warn)'}">${l[0]}</span></td><td>${l[1]}</td><td style="text-align:right">${l[2]}</td></tr>`).join('') + '</table>' : '<span style="color:var(--mute);font-size:13px">Waiting for your first command…</span>';
}

function applyState(st) {
    S.sales = st.sales;
    S.buy = st.buy;
    S.exp = st.exp;
    S.profit = st.profit;
    S.log = st.log || [];
    S.inv = Object.fromEntries(Object.entries(st.inventory).map(([k, v]) => [k, Object.assign({ sold: 0, cost: 0 }, v)]));
    S.cust = st.customers;
    S.tomorrowOverride = (st.tomorrow || []).map(x => ['', x]);
}

/* ---- orb visual ---- */
const cv = $('orb');
const cx = cv.getContext('2d');
let mode = 'idle';
let level = 0;
let tt = 0;
let ph = 0;
let ana = null;
let buf = null;

function size() {
    const d = devicePixelRatio || 1;
    const w = cv.clientWidth;
    cv.width = cv.height = w * d;
    cx.setTransform(d, 0, 0, d, 0, 0);
}
addEventListener('resize', size);
size();
const NP = 2600;
const PTS = [];
const CORE = [];
const RINGS = [];
for (let i = 0; i < NP; i++) {
    const y = 1 - 2 * (i + .5) / NP;
    const r = Math.sqrt(1 - y * y);
    const a = i * 2.39996;
    PTS.push({ x: Math.cos(a) * r, y, z: Math.sin(a) * r, s: Math.random(), o: Math.random() * 6.28, l: .025 + Math.random() * .07 });
}
for (let i = 0; i < 320; i++) {
    const u = Math.random();
    const v = Math.random() * 6.28;
    const w2 = Math.acos(2 * Math.random() - 1);
    const r = .62 * Math.cbrt(u);
    CORE.push({ x: r * Math.sin(w2) * Math.cos(v), y: r * Math.sin(w2) * Math.sin(v), z: r * Math.cos(w2) });
}
for (let i = 0; i < 6; i++)
    RINGS.push({ r: 1.08 + i * .1, tx: Math.random() * 3, tz: Math.random() * 3, sp: (i % 2 ? -1 : 1) * (.25 + i * .07), n: 70 + i * 14 });

/* inner structured core: two nested icosahedra (wireframe) */
const PHI = (1 + Math.sqrt(5)) / 2;
const ICO = [];
const ICOE = [];
[[0, 1, PHI], [0, -1, PHI], [0, 1, -PHI], [0, -1, -PHI], [1, PHI, 0], [-1, PHI, 0], [1, -PHI, 0], [-1, -PHI, 0], [PHI, 0, 1], [-PHI, 0, 1], [PHI, 0, -1], [-PHI, 0, -1]].forEach(v => {
    const n = Math.hypot(v[0], v[1], v[2]);
    ICO.push({ x: v[0] / n, y: v[1] / n, z: v[2] / n });
});
(function () {
    const D = (a, b) => Math.hypot(ICO[a].x - ICO[b].x, ICO[a].y - ICO[b].y, ICO[a].z - ICO[b].z);
    let md = 9;
    for (let i = 0; i < 12; i++)
        for (let j = i + 1; j < 12; j++)
            md = Math.min(md, D(i, j));
    for (let i = 0; i < 12; i++)
        for (let j = i + 1; j < 12; j++)
            if (D(i, j) < md * 1.01)
                ICOE.push([i, j]);
})();

function draw() {
    const w = cv.clientWidth;
    const c = w / 2;
    const light = document.documentElement.dataset.theme === 'light';
    tt += .016;
    cx.clearRect(0, 0, w, w);
    let target = mode === 'idle' ? .08 : mode === 'think' ? .35 : mode === 'speak' ? .4 + .35 * Math.abs(Math.sin(tt * 9) * Math.sin(tt * 3.1)) : .1;
    if (mode === 'listen') {
        if (ana) {
            ana.getByteFrequencyData(buf);
            target = Math.min(1, buf.reduce((x, y) => x + y, 0) / buf.length / 90);
        }
        else
            target = .3 + .3 * Math.abs(Math.sin(tt * 7));
    }
    level += (target - level) * .12;
    /* expansion cycle: the whole body swells outward, then pulls back in */
    ph += .016 * (mode === 'idle' ? .9 : mode === 'think' ? 2.4 : mode === 'speak' ? 1.9 : 1.6);
    const ex = Math.min(1.2, Math.pow(.5 + .5 * Math.sin(ph), 1.6) * (.95 + level * .9));
    const hue = light ? (mode === 'listen' ? [226, 64, 48] : mode === 'speak' ? [11, 143, 128] : [214, 128, 8]) : (mode === 'listen' ? [255, 120, 40] : mode === 'speak' ? [255, 226, 160] : [255, 181, 46]);
    const col = a => `rgba(${hue[0]},${hue[1]},${hue[2]},${light ? Math.min(1, a * 1.3) : a})`;
    const R = w * .235 * (1 + ex * .14 + level * .08);
    const ry = tt * .32;
    const rx = .4 + Math.sin(tt * .21) * .2;
    const cy_ = Math.cos(ry);
    const sy = Math.sin(ry);
    const cp = Math.cos(rx);
    const sp = Math.sin(rx);
    const P = (x, y, z) => {
        let X = x * cy_ + z * sy;
        let Z = -x * sy + z * cy_;
        let Y = y * cp - Z * sp;
        Z = y * sp + Z * cp;
        const k = 2.6 / (2.6 - Z * .6);
        return [c + X * R * k, c + Y * R * k, Z];
    };
    cx.globalCompositeOperation = light ? 'source-over' : 'lighter';
    const g = cx.createRadialGradient(c, c, R * .1, c, c, R * 1.9);
    g.addColorStop(0, col((.22 + level * .3 + ex * .1) * (light ? .5 : 1)));
    g.addColorStop(.5, col(light ? .03 : .06));
    g.addColorStop(1, 'rgba(0,0,0,0)');
    cx.fillStyle = g;
    cx.beginPath();
    cx.arc(c, c, R * 1.9, 0, 7);
    cx.fill();
    // fragment shell: pieces burst outward in a travelling wave and stretch as the body expands
    const B = [[], [], [], []];
    for (const p of PTS) {
        const wave = Math.max(0, Math.sin(ph * 1.6 - (p.y + 1) * 2.4 + p.o * .3));
        const d = Math.min(1.55, 1 + ex * .26 * (.4 + p.s * .8) + wave * wave * (.1 + level * .3) + .04 * Math.sin(p.o + tt * 2.2) * (.4 + level * 2) + (p.s > .9 ? level * .32 * p.s : 0));
        const L = p.l * 1.7 * (1 + level * 2.2 + ex * 1.4);
        const n = Math.hypot(p.x, p.z) || 1;
        const tx = -p.z / n;
        const tz = p.x / n;
        const a1 = P(p.x * d, p.y * d, p.z * d);
        const a2 = P(p.x * d + tx * L, p.y * d, p.z * d + tz * L);
        B[Math.min(3, Math.max(0, Math.floor((a1[2] + 1) * 2)))].push(a1, a2);
    }
    B.forEach((arr, i) => {
        cx.beginPath();
        for (let k = 0; k < arr.length; k += 2) {
            cx.moveTo(arr[k][0], arr[k][1]);
            cx.lineTo(arr[k + 1][0], arr[k + 1][1]);
        }
        cx.strokeStyle = col((.26 + i * .27 + ex * .06) * (light ? .62 : 1));
        cx.lineWidth = (.9 + i * .4) * (light ? .8 : 1);
        cx.stroke();
    });
    // broken orbit rings (they widen with the expansion)
    RINGS.forEach((q, i) => {
        const rr = q.r * (1 + ex * .1 + level * .05);
        cx.beginPath();
        for (let k = 0; k < q.n; k++) {
            if (k % 4 === 3)
                continue;
            const a = k / q.n * 6.283 + tt * q.sp;
            const b = a + .9 / q.n * 6.283 * (1 + level);
            const pt = t => {
                let x = Math.cos(t) * rr;
                let y = 0;
                let z = Math.sin(t) * rr;
                let y2 = y * Math.cos(q.tx) - z * Math.sin(q.tx);
                let z2 = y * Math.sin(q.tx) + z * Math.cos(q.tx);
                let x2 = x * Math.cos(q.tz) - y2 * Math.sin(q.tz);
                let y3 = x * Math.sin(q.tz) + y2 * Math.cos(q.tz);
                return P(x2, y3, z2);
            };
            const A = pt(a);
            const Bb = pt(b);
            cx.moveTo(A[0], A[1]);
            cx.lineTo(Bb[0], Bb[1]);
        }
        cx.strokeStyle = col(.5);
        cx.lineWidth = 1.6 + (i % 3) * .5;
        cx.stroke();
    });
    // inner structured core: two counter-rotating icosahedra joined by spokes
    const cs = Math.cos;
    const sn = Math.sin;
    const spin = (p, a, b, s) => {
        let x = p.x * cs(a) + p.z * sn(a);
        let z = -p.x * sn(a) + p.z * cs(a);
        let y = p.y * cs(b) - z * sn(b);
        z = p.y * sn(b) + z * cs(b);
        return P(x * s, y * s, z * s);
    };
    const rOut = .58 * (1 + ex * .12 + level * .1);
    const rIn = .3 * (1 - ex * .1 + level * .12);
    const OUT = ICO.map(p => spin(p, tt * .7, .5 + tt * .2, rOut));
    const IN = ICO.map(p => spin(p, -tt * 1.1, -.4 - tt * .3, rIn));
    const wire = (V, al, lw) => {
        cx.beginPath();
        ICOE.forEach(e => {
            cx.moveTo(V[e[0]][0], V[e[0]][1]);
            cx.lineTo(V[e[1]][0], V[e[1]][1]);
        });
        cx.strokeStyle = col(al);
        cx.lineWidth = lw;
        cx.stroke();
    };
    wire(OUT, .5, 1);
    wire(IN, .85, 1.2);
    cx.beginPath();
    for (let i = 0; i < 12; i++) {
        cx.moveTo(OUT[i][0], OUT[i][1]);
        cx.lineTo(IN[i][0], IN[i][1]);
    }
    cx.strokeStyle = col(.28);
    cx.lineWidth = .8;
    cx.stroke();
    cx.fillStyle = col(.95);
    OUT.concat(IN).forEach(q => {
        const s = 2 + (q[2] + 1) * 1.3 + level * 2;
        cx.fillRect(q[0] - s / 2, q[1] - s / 2, s, s);
    });
    // dense nucleus dust inside the inner core
    const ang = -tt * .9;
    const ca = Math.cos(ang);
    const sa = Math.sin(ang);
    cx.fillStyle = col(.9);
    for (const p of CORE) {
        const q = P(.5 * (p.x * ca - p.z * sa), .5 * p.y, .5 * (p.x * sa + p.z * ca));
        const s = 1 + (q[2] + 1) * .7 + level * 1.2;
        cx.fillRect(q[0], q[1], s, s);
    }
    const h = cx.createRadialGradient(c, c, 0, c, c, R * .5 * (1 + ex * .2));
    h.addColorStop(0, light ? col(.3 + level * .3 + ex * .1) : 'rgba(255,245,220,' + (.4 + level * .4 + ex * .15) + ')');
    h.addColorStop(1, col(0));
    cx.fillStyle = h;
    cx.beginPath();
    cx.arc(c, c, R * .5 * (1 + ex * .2), 0, 7);
    cx.fill();
    cx.globalCompositeOperation = 'source-over';
    requestAnimationFrame(draw);
}
draw();

/* ---- voice ---- */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null;
const FILE = location.protocol === 'file:'; // Chrome never remembers mic permission on file:// pages
const WAKE = /\b(?:hi|hey|hello|hallo|helo|hai|okay|ok)[\s,.!-]*(?:aurora|arora|aurore|aurra|orora|ora)\b(?:[\s,.!-]*infix)?/i;
let wakeOn = false;
let armed = false;
let busy = false;
let recRunning = false;
let armTimer = null;
let stream = null;
let micReady = false;
let ac = null;
const setMode = (m, s) => {
    mode = m;
    $('status').textContent = s;
};
const idleText = () => wakeOn ? 'SAY “HELLO AURORA” OR TAP THE ORB' : 'TAP THE ORB AND SPEAK';
const goIdle = () => setMode('idle', idleText());

function speak(t, done) {
    try {
        if (!speechSynthesis || !CFG.voice) {
            done();
            return;
        }
        speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(t);
        u.lang = CFG.lang;
        u.rate = CFG.rate;
        u.onend = u.onerror = done;
        setMode('speak', 'AURORA IS SPEAKING');
        speechSynthesis.speak(u);
    }
    catch (e) {
        done();
    }
}

/* short "I'm listening" beep (no speech, so the mic never hears Aurora talking) */
function beep() {
    try {
        if (!ac)
            return;
        const o = ac.createOscillator();
        const g = ac.createGain();
        o.frequency.value = 880;
        g.gain.setValueAtTime(.0001, ac.currentTime);
        g.gain.exponentialRampToValueAtTime(.15, ac.currentTime + .02);
        g.gain.exponentialRampToValueAtTime(.0001, ac.currentTime + .25);
        o.connect(g);
        g.connect(ac.destination);
        o.start();
        o.stop(ac.currentTime + .26);
    }
    catch (e) {
    }
}

/* ---- microphone: asked for ONCE, and the same stream is reused for the orb's level meter ---- */
let micPromise = null;

function ensureMic() {
    if (micReady)
        return Promise.resolve(true);
    if (micPromise)
        return micPromise; // never fire a second request while one is pending
    micPromise = navigator.mediaDevices.getUserMedia({ audio: true }).then(s => {
        stream = s;
        ac = new (window.AudioContext || window.webkitAudioContext)();
        const src = ac.createMediaStreamSource(s);
        ana = ac.createAnalyser();
        ana.fftSize = 64;
        buf = new Uint8Array(ana.frequencyBinCount);
        src.connect(ana);
        micReady = true;
        return true;
    }).catch(() => {
        micPromise = null;
        return false;
    });
    return micPromise;
}

/* ---- recognition control ---- */
function startRec() {
    if (!rec || recRunning || busy)
        return;
    try {
        rec.start();
    }
    catch (e) {
        setTimeout(startRec, 600);
    }
}

function pauseRec() {
    busy = true;
    try {
        rec.abort();
    }
    catch (e) {
    }
}

function resumeRec() {
    busy = false;
    if (wakeOn || armed)
        setTimeout(startRec, 400);
}

function arm() {
    armed = true;
    clearTimeout(armTimer);
    setMode('listen', 'LISTENING…');
    beep();
    armTimer = setTimeout(() => {
        if (armed && !busy) {
            armed = false;
            goIdle();
        }
    }, 10000); // give up after 10 s of silence
}

function disarm() {
    armed = false;
    clearTimeout(armTimer);
    goIdle();
}

async function handle(text) {
    pauseRec();
    armed = false;
    clearTimeout(armTimer);
    $('you').textContent = 'You: “' + text + '”';
    setMode('think', 'PROCESSING…');
    let reply;
    const before = JSON.stringify(S);
    try {
        if (typeof AuroraBackend.process === 'function') {
            const r = await AuroraBackend.process(text, CFG);
            reply = r.reply;
            if (r.state)
                applyState(r.state);
        }
        else {
            await new Promise(r => setTimeout(r, 700));
            reply = demoProcess(text);
            S.tomorrowOverride = null;
        }
    }
    catch (e) {
        reply = 'I couldn’t reach the server. Please try again.';
        $('conn').textContent = 'Connection issue';
    }
    $('nova').textContent = reply;
    if (JSON.stringify(S) !== before) {
        hist.push(before);
        if (hist.length > 20)
            hist.shift();
    }
    render();
    updUndo();
    glowPanels();
    speak(reply, () => {
        goIdle();
        resumeRec();
    });
}
if (SR) {
    rec = new SR();
    rec.lang = CFG.lang;
    rec.interimResults = true;
    rec.continuous = true;
    rec.onstart = () => {
        recRunning = true;
    };
    rec.onresult = e => {
        for (let i = e.resultIndex; i < e.results.length; i++) {
            const r = e.results[i];
            const txt = r[0].transcript.trim();
            if (busy)
                return;
            if (!armed) {
                if (!WAKE.test(txt))
                    continue; // not for us: ignore background talk
                arm();
            }
            const cmd = txt.replace(WAKE, '').replace(/^[\s,.!-]+/, '').trim();
            $('you').textContent = 'Hearing: “' + (cmd || '…') + '”';
            if (r.isFinal && cmd.length > 1) {
                handle(cmd);
                return;
            }
        }
    };
    rec.onend = () => {
        recRunning = false;
        if (busy)
            return;
        if (wakeOn || armed)
            setTimeout(startRec, 300);
    }; // Chrome ends sessions on silence: quietly restart
    rec.onerror = e => {
        if (e.error === 'not-allowed' || e.error === 'service-not-allowed') {
            wakeOn = false;
            armed = false;
            setMode('idle', 'ALLOW MICROPHONE ACCESS');
        }
        else if (e.error === 'network') {
            $('conn').textContent = 'Speech service unreachable';
        }
    };
}
else {
    $('conn').textContent = 'Demo mode (no mic support)';
    $('status').textContent = 'VOICE NOT SUPPORTED · USE EXAMPLES';
}

/* tap the orb / dock mic = same as saying "Hi Aurora" */
async function toggle() {
    if (!rec)
        return;
    try {
        speechSynthesis.cancel();
    }
    catch (e) {
    }
    if (armed) {
        disarm();
        return;
    }
    if (!await ensureMic()) {
        setMode('idle', 'ALLOW MICROPHONE ACCESS');
        return;
    }
    if (ac && ac.state === 'suspended')
        ac.resume();
    wakeOn = true; // after the first tap, keep listening for the wake word
    busy = false;
    arm();
    startRec();
}
cv.onclick = toggle;
cv.onkeydown = e => {
    if (e.key === 'Enter')
        toggle();
};
addEventListener('keydown', e => {
    if (e.code === 'Space' && e.target === document.body) {
        e.preventDefault();
        toggle();
    }
});

/* hands-free start: ask for the mic once on page load, then keep listening for "Hi Aurora" */
async function boot() {
    if (!rec)
        return;
    if (FILE) {
        $('conn').textContent = 'Tip: use localhost so the mic prompt does not repeat';
        goIdle();
        return;
    }
    if (navigator.permissions && navigator.permissions.query) {
        try {
            const p = await navigator.permissions.query({ name: 'microphone' });
            p.onchange = () => {
                if (p.state === 'granted' && !wakeOn)
                    boot();
            };
        }
        catch (e) {
        }
    }
    if (await ensureMic()) {
        wakeOn = true;
        goIdle();
        startRec();
    }
    else {
        goIdle();
        addEventListener('pointerdown', async () => {
            if (!wakeOn && await ensureMic()) {
                wakeOn = true;
                goIdle();
                startRec();
            }
        }, { once: true });
    } // browsers that need a tap first
}
boot();
const samples = ['Sold 5 kg rice to Ravi for 300 rupees, he paid 200', 'Bought 20 kg sugar for 760', 'Spent 500 on electricity', 'Ravi paid 150', 'What should I do tomorrow?', 'Sold 8 packets biscuits to Meena for 200 on credit'];
$('demo').innerHTML = samples.map(s => `<button>${s}</button>`).join('');
document.querySelectorAll('#demo button').forEach(b => b.onclick = () => handle(b.textContent));

/* ===== Capabilities cards (front end only) ===== */
const CAPS = [
    ['Understands the transaction', 'Listens to natural speech and works out what you mean: item, quantity, price and customer.', 'M3 12h2M7 7v10M11 4v16M15 8v8M19 11v2', 'Sold 5 kg rice to Ravi for 300'],
    ['Creates sales & purchase records', 'Turns every sentence into a clean, dated entry in your transaction stream.', 'M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h5', 'Bought 20 kg sugar for 760'],
    ['Updates inventory', 'Stock goes down on sales and up on purchases, instantly and automatically.', 'M3 8l9-5 9 5v8l-9 5-9-5zM3 8l9 5 9-5M12 13v8', 'How much rice is left?'],
    ['Calculates profit & expenses', 'Tracks what you earn and spend, and shows today’s profit in real time.', 'M4 19V5M4 19h16M8 15l4-4 3 3 5-6', 'Spent 500 on electricity'],
    ['Updates customer credit', 'Remembers who owes you what, and clears it when they pay back.', 'M3 6h18v12H3zM3 10h18M7 15h4', 'Ravi paid 150'],
    ['Checks if stock needs replenishment', 'Flags items that fall below their safe level before you run out.', 'M20 11a8 8 0 0 0-14-4L4 9M4 4v5h5M4 13a8 8 0 0 0 14 4l2-2M20 20v-5h-5', 'What needs reordering?'],
    ['Predicts potential shortages', 'Looks at how fast things sell and warns you how many days of stock remain.', 'M12 3a9 9 0 1 0 9 9M12 7a5 5 0 1 0 5 5M12 12l7-7', 'Will anything run short?'],
    ['Recommends for tomorrow', 'Gives a short action plan: what to order, who to remind, what to push.', 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2', 'What should I do tomorrow?']
];
$('caps').innerHTML = CAPS.map((c, i) => `<article class="cap-card"><span class="no">0${i + 1}</span><div class="ic"><svg viewBox="0 0 24 24"><path d="${c[2]}"/></svg></div><h3>${c[0]}</h3><p>${c[1]}</p><q>“${c[3]}”</q></article>`).join('');
render();

/* ===== Voice dock waveform (front end only) ===== */
(function () {
    const w = document.getElementById('wave');
    if (!w)
        return;
    for (let i = 0; i < 32; i++)
        w.appendChild(document.createElement('i'));
    const bars = [...w.children];
    const dock = document.getElementById('dock');
    const dl = document.getElementById('dockLabel');
    const labels = { idle: 'Say “Hello Aurora” or tap the mic', listen: 'Listening…', think: 'Thinking…', speak: 'Aurora is speaking' };
    let t = 0;
    (function f() {
        t += .09;
        bars.forEach((b, i) => {
            const e = Math.sin(i * .5 + t) * .5 + .5;
            const h = 4 + (mode === 'idle' ? e * 5 : e * (8 + level * 46));
            b.style.height = h + 'px';
        });
        dock.dataset.mode = mode;
        dl.textContent = mode === 'idle' && !wakeOn ? 'Tap the mic and speak' : (labels[mode] || labels.idle);
        requestAnimationFrame(f);
    })();
    document.getElementById('dockMic').onclick = toggle;
})();

/* ===== Account (front-end only: accounts are stored in this browser's localStorage) ===== */
(function () {
    const $ = id => document.getElementById(id);
    const KU = 'aurora.users';
    const KS = 'aurora.session';
    const load = k => {
        try {
            return JSON.parse(localStorage.getItem(k));
        }
        catch (e) {
            return null;
        }
    };
    const users = () => load(KU) || {};
    const save = u => {
        try {
            localStorage.setItem(KU, JSON.stringify(u));
        }
        catch (e) {
        }
    };
    const panel = $('acct');
    const scrim = $('acctScrim');
    const btn = $('acctBtn');
    const form = $('authForm');
    let signup = false;
    let lastFocus = null;
    async function hash(pw, salt) {
        try {
            const k = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveBits']);
            const b = await crypto.subtle.deriveBits({ name: 'PBKDF2', salt: new TextEncoder().encode(salt), iterations: 100000, hash: 'SHA-256' }, k, 256);
            return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
        }
        catch (e) {
            let h = 5381;
            const s = salt + pw;
            for (let i = 0; i < s.length; i++)
                h = (h * 33 ^ s.charCodeAt(i)) >>> 0;
            return 'x' + h;
        }
    }
    const initial = n => (n || '?').trim().charAt(0).toUpperCase();
    const current = () => {
        const e = load(KS);
        return e ? users()[e] || null : null;
    };
    const GUEST = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg>';
    function paint() {
        const u = current();
        $('vAuth').hidden = !!u;
        $('vProfile').hidden = !u;
        $('acctTitle').textContent = u ? 'Account' : 'Welcome';
        if (u) {
            $('acctAv').textContent = initial(u.name);
            $('acctName').textContent = u.name.split(' ')[0];
            btn.setAttribute('aria-label', 'Open account for ' + u.name);
            $('pAv').textContent = initial(u.name);
            $('pName').textContent = u.name;
            $('pMail').textContent = u.email;
            $('pBiz').textContent = u.biz || '—';
            $('pSince').textContent = new Date(u.created).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
        }
        else {
            $('acctAv').innerHTML = GUEST;
            $('acctName').textContent = 'Log in';
            btn.setAttribute('aria-label', 'Open account');
        }
    }
    function mode(up) {
        signup = up;
        form.classList.toggle('signup', up);
        $('tabIn').setAttribute('aria-selected', String(!up));
        $('tabUp').setAttribute('aria-selected', String(up));
        $('authGo').textContent = up ? 'Create account' : 'Log in';
        $('authSub').textContent = up ? 'Create an account to keep your business in one place.' : 'Welcome back. Log in to see your business.';
        $('fPass').autocomplete = up ? 'new-password' : 'current-password';
        $('authErr').textContent = '';
    }
    function open() {
        lastFocus = document.activeElement;
        paint();
        panel.classList.add('open');
        scrim.classList.add('open');
        panel.setAttribute('aria-hidden', 'false');
        setTimeout(() => {
            (current() ? $('pOut') : signup ? $('fName') : $('fEmail')).focus();
        }, 60);
    }
    function close() {
        panel.classList.remove('open');
        scrim.classList.remove('open');
        panel.setAttribute('aria-hidden', 'true');
        if (lastFocus && lastFocus.focus)
            lastFocus.focus();
    }
    const say = t => {
        const n = $('nova');
        if (n)
            n.textContent = t;
    };
    btn.onclick = open;
    $('acctClose').onclick = close;
    scrim.onclick = close;
    addEventListener('keydown', e => {
        if (e.key === 'Escape' && panel.classList.contains('open'))
            close();
    });
    panel.addEventListener('keydown', e => {
        if (e.key !== 'Tab')
            return; // keep Tab inside the open panel
        const f = [...panel.querySelectorAll('button,input')].filter(x => x.offsetParent !== null);
        if (!f.length)
            return;
        const a = f[0];
        const z = f[f.length - 1];
        if (e.shiftKey && document.activeElement === a) {
            e.preventDefault();
            z.focus();
        }
        else if (!e.shiftKey && document.activeElement === z) {
            e.preventDefault();
            a.focus();
        }
    });
    $('tabIn').onclick = () => mode(false);
    $('tabUp').onclick = () => mode(true);
    form.onsubmit = async (ev) => {
        ev.preventDefault();
        const err = $('authErr');
        err.textContent = '';
        const email = $('fEmail').value.trim().toLowerCase();
        const pw = $('fPass').value;
        const name = $('fName').value.trim();
        const biz = $('fBiz').value.trim();
        if (!/^\S+@\S+\.\S+$/.test(email)) {
            err.textContent = 'Enter a valid email address.';
            return;
        }
        if (pw.length < 6) {
            err.textContent = 'Password must be at least 6 characters.';
            return;
        }
        const U = users();
        if (signup) {
            if (!name) {
                err.textContent = 'Please enter your name.';
                return;
            }
            if (U[email]) {
                err.textContent = 'An account with this email already exists. Try logging in.';
                return;
            }
            const salt = [...crypto.getRandomValues(new Uint8Array(8))].join('');
            U[email] = { name, biz, email, salt, hash: await hash(pw, salt), created: Date.now() };
            save(U);
        }
        else {
            const u = U[email];
            if (!u || u.hash !== await hash(pw, u.salt)) {
                err.textContent = 'Email or password is incorrect.';
                return;
            }
        }
        try {
            localStorage.setItem(KS, JSON.stringify(email));
        }
        catch (e) {
        }
        form.reset();
        paint();
        say('Welcome' + (signup ? '' : ' back') + ', ' + U[email].name.split(' ')[0] + '. How can I help with the business?');
        close();
    };
    $('pOut').onclick = () => {
        try {
            localStorage.removeItem(KS);
        }
        catch (e) {
        }
        paint();
        mode(false);
        say('You’ve been signed out.');
        close();
    };
    $('pDel').onclick = () => {
        const u = current();
        if (!u || !confirm('Delete your account on this device? This cannot be undone.'))
            return;
        const U = users();
        delete U[u.email];
        save(U);
        try {
            localStorage.removeItem(KS);
        }
        catch (e) {
        }
        paint();
        mode(false);
        close();
    };
    mode(false);
    paint();
})();

/* ===== Settings + Theme (light / dark). Saved in this browser; dark is the default ===== */
(function () {
    const $ = id => document.getElementById(id);
    const root = document.documentElement;
    const K = 'aurora.theme';
    const panel = $('settings');
    const scrim = $('setScrim');
    const btn = $('setBtn');
    const opts = [...document.querySelectorAll('.th')];
    const meta = document.querySelector('meta[name="theme-color"]');
    let last = null;
    let tmr;
    function apply(t, animate) {
        t = t === 'light' ? 'light' : 'dark';
        if (animate) {
            root.classList.add('tt');
            clearTimeout(tmr);
            tmr = setTimeout(() => root.classList.remove('tt'), 500);
        }
        root.dataset.theme = t;
        if (meta)
            meta.content = t === 'light' ? '#FFF4E0' : '#06070C';
        opts.forEach(o => o.setAttribute('aria-checked', String(o.dataset.theme === t)));
    }
    apply(root.dataset.theme);
    opts.forEach(o => o.onclick = () => {
        apply(o.dataset.theme, true);
        try {
            localStorage.setItem(K, o.dataset.theme);
        }
        catch (e) {
        }
    });
    function open() {
        const a = $('acct');
        if (a && a.classList.contains('open'))
            $('acctClose').click();
        last = document.activeElement;
        panel.classList.add('open');
        scrim.classList.add('open');
        panel.setAttribute('aria-hidden', 'false');
        setTimeout(() => {
            (opts.find(o => o.getAttribute('aria-checked') === 'true') || $('setClose')).focus();
        }, 60);
    }
    function close() {
        panel.classList.remove('open');
        scrim.classList.remove('open');
        panel.setAttribute('aria-hidden', 'true');
        if (last && last.focus)
            last.focus();
    }
    btn.onclick = open;
    $('setClose').onclick = close;
    scrim.onclick = close;
    addEventListener('keydown', e => {
        if (e.key === 'Escape' && panel.classList.contains('open'))
            close();
    });
    panel.addEventListener('keydown', e => {
        if (e.key !== 'Tab')
            return;
        const f = [...panel.querySelectorAll('button,input,select')].filter(x => x.offsetParent !== null);
        if (!f.length)
            return;
        const a = f[0];
        const z = f[f.length - 1];
        if (e.shiftKey && document.activeElement === a) {
            e.preventDefault();
            z.focus();
        }
        else if (!e.shiftKey && document.activeElement === z) {
            e.preventDefault();
            a.focus();
        }
    });
})();

/* ===== Draw attention to Live inventory + Customer credit for ~2 s after each command ===== */
let glowT;

function glowPanels() {
    const ps = document.querySelectorAll('.two > .glass');
    ps.forEach(p => {
        p.classList.remove('glow-line');
        void p.offsetWidth;
        p.classList.add('glow-line');
    });
    clearTimeout(glowT);
    glowT = setTimeout(() => ps.forEach(p => p.classList.remove('glow-line')), 2000);
}

/* ===== Shop settings wiring + undo + JSON export ===== */
(function () {
    const K = 'aurora.settings';
    const root = document.documentElement;
    const save = () => {
        try {
            localStorage.setItem(K, JSON.stringify(CFG));
        }
        catch (e) {
        }
    };
    function bind(id, key, get) {
        const e = $(id);
        if (!e)
            return;
        const chk = e.type === 'checkbox';
        if (chk)
            e.checked = !!CFG[key];
        else
            e.value = CFG[key];
        e.addEventListener(chk ? 'change' : 'input', () => {
            CFG[key] = get(e);
            save();
            if (key === 'lang' && rec)
                rec.lang = CFG.lang;
            if (key === 'big')
                root.classList.toggle('big', CFG.big);
        });
    }
    bind('sShop', 'shop', e => e.value.trim());
    bind('sGst', 'gst', e => e.value.trim().toUpperCase());
    bind('sLang', 'lang', e => e.value);
    bind('sRate', 'rate', e => +e.value);
    bind('sVoice', 'voice', e => e.checked);
    bind('sCredit', 'credit', e => Math.max(0, +e.value || 0));
    bind('sBig', 'big', e => e.checked);
    root.classList.toggle('big', !!CFG.big);
    $('undo').onclick = () => {
        const p = hist.pop();
        if (!p)
            return;
        Object.assign(S, JSON.parse(p));
        S.tomorrowOverride = null;
        render();
        updUndo();
        $('nova').textContent = 'Last entry undone.';
    };
    $('sExport').onclick = () => {
        if (!S.log.length) {
            $('nova').textContent = 'Nothing to export yet. Add an entry first.';
            return;
        }
        const rows = S.log.map(r => ({ type: r[0], details: r[1], amount: +String(r[2]).replace(/[^\d.-]/g, '') || 0 }));
        const data = { exported_at: new Date().toISOString(), shop: CFG.shop || '', entries: rows };
        const a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }));
        a.download = 'aurora-entries-' + new Date().toISOString().slice(0, 10) + '.json';
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    };
    $('sClear').onclick = () => {
        if (!confirm('Clear all entries and restore the starting stock? This cannot be undone.'))
            return;
        Object.assign(S, JSON.parse(S0));
        S.tomorrowOverride = null;
        hist.length = 0;
        render();
        updUndo();
        $('nova').textContent = 'All entries cleared.';
    };
})();

function updUndo() {
    const b = $('undo');
    if (b)
        b.disabled = !hist.length;
}

/* ===== Step 1: hero "Start talking" button (added) ===== */
(function () {
    const b = document.getElementById('ctaTalk');
    const o = document.getElementById('orb');
    if (b && o)
        b.addEventListener('click', () => o.click());
})();

/* ===== Fix: lock page scroll while a side panel is open (removes the double scrollbar) ===== */
(function () {
    const ps = [...document.querySelectorAll('.acct')];
    const root = document.documentElement;
    if (!('MutationObserver' in window))
        return;
    const sync = () => root.classList.toggle('panel-open', ps.some(p => p.classList.contains('open')));
    const mo = new MutationObserver(sync);
    ps.forEach(p => mo.observe(p, { attributes: true, attributeFilter: ['class'] }));
})();

/* ===== Home page addition: temporary bill popup (added) =====
   BACKEND: set window.AuroraBackend.generateBill = async (text, settings) => ({ "Bill no":"A-101", "Customer":"Ravi", "Total":300 })
   It can return any dictionary (key-value pairs); every pair is shown on the bill.
   Change AuroraBill.trigger to the exact command your teammate gives you.
   AuroraBill.seconds is how long the bill stays on screen (5 to 7 is a good range). */
(function () {
    const B = window.AuroraBill = { trigger: /\bbill\b/i, seconds: 6, show: showBill };
    const pretty = k => {
        const s = String(k).replace(/_/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2').trim();
        return s.charAt(0).toUpperCase() + s.slice(1);
    };
    const MONEY = /amount|total|price|paid|balance|due|tax|gst|discount|cost|rate|change/i;
    function fmt(k, v) {
        if (v === null || v === undefined || v === '')
            return '—';
        if (typeof v === 'number')
            return MONEY.test(k) ? money(v) : v.toLocaleString('en-IN');
        if (typeof v === 'boolean')
            return v ? 'Yes' : 'No';
        if (Array.isArray(v))
            return v.map(x => x && typeof x === 'object' ? Object.values(x).join(' × ') : x).join(', ');
        if (typeof v === 'object')
            return Object.entries(v).map(e => pretty(e[0]) + ': ' + e[1]).join(', ');
        return String(v);
    }
    function demoBill() {
        const e = S.log.find(r => r[0] === 'Sale');
        const now = new Date();
        if (!e)
            return { Note: 'No sale to bill yet. Record a sale first.' };
        const p = String(e[1]).split(' → ');
        return { 'Bill no': 'AUR-' + String(now.getTime()).slice(-6), Date: now.toLocaleDateString('en-IN'), Customer: p[1] || 'Walk-in customer', Item: p[0], Total: e[2] };
    }
    function hide(c) {
        if (!c || c.classList.contains('out'))
            return;
        c.classList.add('out');
        setTimeout(() => c.remove(), 300);
    }
    function showBill(d) {
        const old = document.getElementById('billCard');
        if (old)
            old.remove();
        const c = document.createElement('aside');
        c.id = 'billCard';
        c.className = 'bill';
        c.setAttribute('role', 'status');
        const h = document.createElement('div');
        h.className = 'bill-h';
        const t = document.createElement('b');
        t.textContent = CFG.shop || 'Aurora Infix';
        const tag = document.createElement('span');
        tag.textContent = 'BILL · ' + new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
        const x = document.createElement('button');
        x.type = 'button';
        x.className = 'bill-x';
        x.setAttribute('aria-label', 'Close bill');
        x.textContent = '×';
        x.onclick = () => hide(c);
        h.append(t, tag, x);
        const dl = document.createElement('dl');
        dl.className = 'bill-b';
        Object.entries(d).forEach(([k, v]) => {
            const r = document.createElement('div');
            r.className = 'bl' + (/^(grand[ _]?)?total$|amount[ _]?due|net[ _]?amount/i.test(k) ? ' big' : '');
            const a = document.createElement('dt');
            const b = document.createElement('dd');
            a.textContent = pretty(k);
            b.textContent = fmt(k, v);
            r.append(a, b);
            dl.appendChild(r);
        });
        const bar = document.createElement('i');
        bar.className = 'bill-t';
        bar.style.setProperty('--t', B.seconds + 's');
        bar.addEventListener('animationend', () => hide(c));
        c.append(h, dl, bar);
        document.body.appendChild(c);
    }
    addEventListener('keydown', e => {
        if (e.key === 'Escape')
            hide(document.getElementById('billCard'));
    });
    const orig = window.handle;
    window.handle = async function (text) {
        if (!B.trigger.test(String(text)))
            return orig.apply(this, arguments);
        pauseRec();
        armed = false;
        clearTimeout(armTimer);
        $('you').textContent = 'You: “' + text + '”';
        setMode('think', 'PROCESSING…');
        let reply = 'Here is the bill.';
        try {
            const d = typeof AuroraBackend.generateBill === 'function' ? await AuroraBackend.generateBill(text, CFG) : demoBill();
            if (!d || typeof d !== 'object')
                throw 0;
            showBill(d);
        }
        catch (e) {
            reply = 'I could not make the bill. Please try again.';
        }
        $('nova').textContent = reply;
        speak(reply, () => {
            goIdle();
            resumeRec();
        });
    };
    const chip = document.createElement('button');
    chip.textContent = 'Show bill';
    chip.onclick = () => window.handle('bill');
    $('demo').appendChild(chip);
})();

/* ===== Text box: click in it, type or dictate (e.g. Wispr Flow), press Enter or Send ===== */
(function () {
    const ta = $('txIn');
    const send = $('txSend');
    const clr = $('txClr');
    if (!ta || !send || !clr)
        return;
    const sync = () => {
        send.disabled = !ta.value.trim();
        clr.disabled = !ta.value;
    };
    function submit() {
        const t = ta.value.trim();
        if (!t)
            return;
        ta.value = '';
        sync();
        window.handle(t);
        ta.focus();
    }
    ta.addEventListener('input', sync);
    ta.addEventListener('keydown', e => {
        if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
            e.preventDefault();
            submit();
        }
    });
    send.addEventListener('click', submit);
    clr.addEventListener('click', () => {
        ta.value = '';
        sync();
        ta.focus();
    });
    sync();
})();

/* ===== Home page addition: after every SALE, a bill replaces the "Type or dictate" box for 2 seconds (added) =====
   The box's contents fade out, the bill shows in the same place, then the bill fades out and the
   "Type or dictate" box comes back exactly as before (your typed text is kept).
   Change window.AuroraSaleBill.seconds to change the time.
   BACKEND: if window.AuroraBackend.generateBill exists it is used for the bill content; otherwise the last sale is used. */
(function () {
    const SB = window.AuroraSaleBill = { seconds: 2, demo: true };
    const box = document.getElementById('tx');
    if (!box)
        return;
    const pretty = k => {
        const s = String(k).replace(/_/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2').trim();
        return s.charAt(0).toUpperCase() + s.slice(1);
    };
    const MONEY = /amount|total|price|paid|balance|due|tax|gst|discount|cost|rate|change/i;
    function fmt(k, v) {
        if (v === null || v === undefined || v === '')
            return '—';
        if (typeof v === 'number')
            return MONEY.test(k) ? money(v) : v.toLocaleString('en-IN');
        if (typeof v === 'boolean')
            return v ? 'Yes' : 'No';
        if (Array.isArray(v))
            return v.map(x => x && typeof x === 'object' ? Object.values(x).join(' × ') : x).join(', ');
        if (typeof v === 'object')
            return Object.entries(v).map(e => pretty(e[0]) + ': ' + e[1]).join(', ');
        return String(v);
    }
    function saleBill(e) {
        const now = new Date();
        const p = String(e[1]).split(' → ');
        return { 'Bill no': 'AUR-' + String(now.getTime()).slice(-6), Date: now.toLocaleDateString('en-IN'), Customer: p[1] || 'Walk-in customer', Item: p[0], Total: e[2] };
    }
    let tShow = null;
    let tGone = null;
    let hadFocus = false;
    function clearBill() {
        clearTimeout(tShow);
        clearTimeout(tGone);
        const old = document.getElementById('saleBill');
        if (old)
            old.remove();
    }
    function restore() {
        clearTimeout(tShow);
        const c = document.getElementById('saleBill');
        box.classList.remove('sale-on');
        if (hadFocus) {
            const ta = document.getElementById('txIn');
            if (ta)
                ta.focus();
            hadFocus = false;
        }
        if (c) {
            c.classList.add('out');
            tGone = setTimeout(() => c.remove(), 300);
        }
    }
    function showSaleBill(d) {
        clearBill();
        if (!box.classList.contains('sale-on'))
            hadFocus = document.activeElement === document.getElementById('txIn');
        const c = document.createElement('aside');
        c.id = 'saleBill';
        c.className = 'sbill';
        c.setAttribute('role', 'status');
        const h = document.createElement('div');
        h.className = 'sbill-h';
        const t = document.createElement('b');
        t.textContent = CFG.shop || 'Aurora Infix';
        const tag = document.createElement('span');
        tag.textContent = 'BILL · ' + new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
        h.append(t, tag);
        const dl = document.createElement('dl');
        dl.className = 'sbill-b';
        Object.entries(d).forEach(([k, v]) => {
            const r = document.createElement('div');
            r.className = 'sl' + (/^(grand[ _]?)?total$|amount[ _]?due|net[ _]?amount/i.test(k) ? ' big' : '');
            const a = document.createElement('dt');
            const b = document.createElement('dd');
            a.textContent = pretty(k);
            b.textContent = fmt(k, v);
            r.append(a, b);
            dl.appendChild(r);
        });
        const bar = document.createElement('i');
        bar.className = 'sbill-t';
        bar.style.setProperty('--t', SB.seconds + 's');
        c.append(h, dl, bar);
        box.appendChild(c);
        c.style.top = Math.max(12, (box.clientHeight - c.offsetHeight) / 2) + 'px'; // middle of the box
        box.classList.add('sale-on');
        tShow = setTimeout(restore, SB.seconds * 1000);
    }
    addEventListener('keydown', e => {
        if (e.key === 'Escape' && box.classList.contains('sale-on'))
            restore();
    });
    const prev = window.handle;
    window.handle = async function (text) {
        const n0 = S.log.length;
        const f0 = JSON.stringify(S.log[0] || null);
        const out = await prev.apply(this, arguments);
        const e = S.log[0];
        if (e && e[0] === 'Sale' && (S.log.length !== n0 || JSON.stringify(e) !== f0)) { // a new sale was just saved
            let d = null;
            try {
                if (typeof AuroraBackend.generateBill === 'function')
                    d = await AuroraBackend.generateBill(text, CFG);
            }
            catch (x) {
                d = null;
            }
            showSaleBill(d && typeof d === 'object' ? d : saleBill(e));
        }
        return out;
    };
    /* one-time demo on page load: shows a sample sale bill (nothing is saved) so you can watch how it works.
       Set window.AuroraSaleBill.demo = false (or delete this block) to turn it off. */
    (function () {
        let tries = 0;
        (function wait() {
            if (!SB.demo)
                return;
            if (document.getElementById('boot') && tries++ < 50) // wait for the welcome screen to finish
                return setTimeout(wait, 300);
            setTimeout(() => {
                if (SB.demo)
                    showSaleBill({ 'Bill no': 'DEMO-001', Date: new Date().toLocaleDateString('en-IN'), Customer: 'Ravi', Item: '5 kg rice', Total: '₹300' });
            }, 800);
        })();
    })();
})();

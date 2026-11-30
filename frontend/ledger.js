/* Live Ledger page (new). Local demo parser; a real backend can replace parse() later. */
const $ = id => document.getElementById(id);
const T = { S: 0, B: 0, E: 0 };
const money = n => '₹' + Math.round(n).toLocaleString('en-IN');
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
$('ldate').textContent = new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

function parse(raw) {
    const t = raw.toLowerCase().replace(/,/g, ' ');
    const type = /\b(sold|sell)\b/.test(t) ? 'Sale' : /\b(bought|purchased|buy)\b/.test(t) ? 'Purchase' : /\b(spent|expense)\b/.test(t) ? 'Expense' : null;
    const m = t.match(/(?:for|at|worth|spent|expense|rs\.?|rupees?|₹)\s*(\d+(?:\.\d+)?)/) || t.match(/(\d+(?:\.\d+)?)\s*(?:rs|rupees?)/);
    if (!type || !m)
        return null;
    const d = raw.trim().replace(/\s*(?:,|\bfor\b|\bat\b|\bworth\b)?\s*(?:rs\.?|₹)?\s*\d+(?:\.\d+)?\s*(?:rupees?|rs)?\s*$/i, '') || raw.trim();
    return { type, amt: +m[1], d: d.charAt(0).toUpperCase() + d.slice(1) };
}

function tween(el, to, from) {
    const s = performance.now();
    (function f(n) {
        const p = reduce ? 1 : Math.min(1, (n - s) / 600);
        el.textContent = money(from + (to - from) * p);
        if (p < 1)
            requestAnimationFrame(f);
    })(s);
}

function totals() {
    const els = { S: $('tS'), B: $('tB'), E: $('tE') };
    const pf = T.S - T.B - T.E;
    const pEl = $('tP');
    for (const k in els) {
        const v = T[k];
        if (els[k].dataset.v != v) {
            tween(els[k], v, +els[k].dataset.v || 0);
            els[k].dataset.v = v;
        }
    }
    tween(pEl, pf, +pEl.dataset.v || 0);
    pEl.dataset.v = pf;
    const box = pEl.parentElement;
    box.classList.toggle('neg', pf < 0);
    box.classList.remove('bump');
    void box.offsetWidth;
    box.classList.add('bump');
}

function coins() {
    if (reduce)
        return;
    const o = $('lmic').getBoundingClientRect();
    const p = $('tP').getBoundingClientRect();
    for (let i = 0; i < 7; i++) {
        const c = document.createElement('i');
        c.className = 'coin';
        c.style.cssText = 'left:' + (o.left + o.width / 2) + 'px;top:' + (o.top + o.height / 2) + 'px;--dx:' + (p.left - o.left - o.width / 2) + 'px;--dy:' + (p.top - o.top - o.height / 2) + 'px;animation-delay:' + (i * 90) + 'ms';
        document.body.appendChild(c);
        setTimeout(() => c.remove(), 1900);
    }
}

function say(msg, bad) {
    const s = $('lst');
    s.textContent = msg;
    if (bad) {
        s.classList.remove('shake');
        void s.offsetWidth;
        s.classList.add('shake');
    }
}

/* ---- backend (app.py -> main.py). If the server is not running, the local demo parser is used. ---- */
const PROCESS_URL = 'http://127.0.0.1:5000/process';

async function askBackend(text) {
    const res = await fetch(PROCESS_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript: text, speak: false })
    });
    let body = null;
    try {
        body = await res.json();
    }
    catch (e) {
    }
    if (!res.ok)
        throw new Error((body && body.error) || 'HTTP ' + res.status);
    return (body && body.result) || {};
}

function writeRow(r) {
    const row = document.createElement('div');
    row.className = 'row ' + r.type;
    [['d', r.d], ['k', r.type], ['a', money(r.amt)]].forEach(([c, v]) => {
        const s = document.createElement('span');
        s.className = c;
        s.textContent = v;
        row.appendChild(s);
    });
    $('rows').appendChild(row);
    $('rows').scrollTop = 1e6;
    T[r.type === 'Sale' ? 'S' : r.type === 'Purchase' ? 'B' : 'E'] += r.amt;
    totals();
    if (r.type === 'Sale')
        coins();
}

async function add(text) {
    const local = parse(text); // used for the amount shown in the ledger row
    say('SENDING TO AURORA…');
    let res;
    try {
        res = await askBackend(text);
    }
    catch (e) {
        if (e instanceof TypeError) { // network error: backend is not running -> demo mode
            if (!local)
                return say('Backend not reachable, and I could not catch that. Try: “Sold 2 kg sugar for 90”.', true);
            writeRow(local);
            return say('WRITTEN (DEMO MODE: BACKEND OFFLINE)');
        }
        return say('Server error: ' + e.message, true);
    }
    const msg = res.message || 'Done.';
    if (!res.success)
        return say(msg, true);
    if (res.data) {
        try {
            sessionStorage.setItem('aurora.lastResult', JSON.stringify({ title: msg, data: res.data }));
        }
        catch (e) {
        }
        return say(msg + ' Open the Tables page to see it.');
    }
    if (res.state)
        return say(msg); // backend is asking for the next step (menu / action / view)
    if (local)
        writeRow(local); // finished action: add it to the ledger on screen
    say(msg);
}
$('lform').addEventListener('submit', e => {
    e.preventDefault();
    const v = $('lin').value.trim();
    if (v) {
        add(v);
        $('lin').value = '';
    }
});
$('lchips').addEventListener('click', e => {
    const b = e.target.closest('button');
    if (b)
        add(b.dataset.t);
});
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null;
let on = false;
$('lmic').addEventListener('click', () => {
    if (!SR)
        return say('Voice is not supported in this browser. Type below instead.', true);
    if (on) {
        rec.stop();
        return;
    }
    let lang = 'en-IN';
    try {
        lang = (JSON.parse(localStorage.getItem('aurora.settings')) || {}).lang || lang;
    }
    catch (e) {
    }
    rec = new SR();
    rec.lang = lang;
    rec.interimResults = false;
    rec.onstart = () => {
        on = true;
        $('lmic').classList.add('on');
        say('LISTENING…');
    };
    rec.onend = () => {
        on = false;
        $('lmic').classList.remove('on');
    };
    rec.onerror = () => say('Could not hear you. Please try again.', true);
    rec.onresult = e => add(e.results[0][0].transcript);
    rec.start();
});

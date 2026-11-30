/* Home (landing) page, new: self-writing ledger demo, language ribbon, scroll reveal */
document.documentElement.classList.add('js');
const $ = id => document.getElementById(id);
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const money = n => '₹' + Math.round(n).toLocaleString('en-IN');
const sleep = ms => new Promise(r => setTimeout(r, ms));
$('hdate').textContent = new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

/* language ribbon */
$('mqt').replaceChildren(...[...Array(2)].flatMap(() => ['Welcome', 'स्वागत है', 'ସ୍ୱାଗତ', 'স্বাগতম', 'வரவேற்கிறோம்', 'స్వాగతం', 'ಸ್ವಾಗತ', 'സ്വാഗതം', 'સ્વાગત છે', 'ਜੀ ਆਇਆਂ ਨੂੰ', 'स्वागत आहे'].map(w => {
    const s = document.createElement('span');
    s.textContent = w;
    return s;
})));

/* scroll reveal */
const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) {
        e.target.classList.add('in');
        io.unobserve(e.target);
    }
}), { threshold: .15 }) : null;
document.querySelectorAll('.rv').forEach(el => io ? io.observe(el) : el.classList.add('in'));

/* self-writing ledger demo */
const SC = [['Sold 5 kg rice to Ravi for 300 rupees', 'Sale', '5 kg rice → Ravi', 300], ['Bought 20 kg sugar for 700 rupees', 'Purchase', '20 kg sugar', 700], ['Spent 150 rupees on electricity', 'Expense', 'Electricity', 150], ['Sold 2 litres oil for 260 rupees', 'Sale', '2 litres oil', 260]];
const T = { S: 0, B: 0, E: 0 };
const K = { Sale: 'S', Purchase: 'B', Expense: 'E' };

function tween(el, to) {
    const from = +el.dataset.v || 0;
    const s = performance.now();
    el.dataset.v = to;
    (function f(n) {
        const p = reduce ? 1 : Math.min(1, (n - s) / 600);
        el.textContent = money(from + (to - from) * p);
        if (p < 1)
            requestAnimationFrame(f);
    })(s);
}

function totals() {
    tween($('hS'), T.S);
    tween($('hB'), T.B);
    tween($('hE'), T.E);
    const p = T.S - T.B - T.E;
    tween($('hP'), p);
    $('hPf').classList.toggle('neg', p < 0);
}

function coins() {
    if (reduce)
        return;
    const o = $('wv').getBoundingClientRect();
    const p = $('hP').getBoundingClientRect();
    for (let i = 0; i < 6; i++) {
        const c = document.createElement('i');
        c.className = 'coin';
        c.style.cssText = 'left:' + (o.left + o.width / 2) + 'px;top:' + (o.top + o.height / 2) + 'px;--dx:' + (p.left - o.left) + 'px;--dy:' + (p.top - o.top) + 'px;animation-delay:' + (i * 90) + 'ms';
        document.body.appendChild(c);
        setTimeout(() => c.remove(), 1800);
    }
}

function addRow(r) {
    const row = document.createElement('div');
    row.className = 'row ' + r[1];
    [['d', r[2]], ['k', r[1]], ['a', money(r[3])]].forEach(([c, v]) => {
        const s = document.createElement('span');
        s.className = c;
        s.textContent = v;
        row.appendChild(s);
    });
    $('hrows').appendChild(row);
    T[K[r[1]]] += r[3];
    totals();
}

async function run() {
    if (reduce) {
        $('hq').textContent = SC[0][0];
        SC.forEach(addRow);
        return;
    }
    for (;;) {
        for (const r of SC) {
            $('wv').classList.add('on');
            $('hq').textContent = '';
            for (const ch of r[0]) {
                $('hq').textContent += ch;
                await sleep(32);
            }
            $('wv').classList.remove('on');
            await sleep(300);
            addRow(r);
            if (r[1] === 'Sale')
                coins();
            await sleep(2100);
        }
        await sleep(3000);
        $('hrows').replaceChildren();
        T.S = T.B = T.E = 0;
        totals();
        $('hq').textContent = '';
        await sleep(700);
    }
}
run();

/* Tables viewer, connected to app.py -> main.py (POST /process).
   Each item in the left list is sent to the backend as: "view" -> <phrase> (the same
   two steps you would speak). The backend answers { result: { message, data } } and
   "data" is drawn as the table. If the server cannot be reached, sample data is shown. */
const DEMO = {
    customers: [{ id: 1, name: 'Ravi', owes: 150, phone: '98xxxxxx01' }, { id: 2, name: 'Meena', owes: 0, phone: null }],
    inventory: [{ item: 'rice', qty: 40, unit: 'kg', cost: 40, min_stock: 15 }, { item: 'sugar', qty: 25, unit: 'kg', cost: 38, min_stock: 10 }, { item: 'oil', qty: 12, unit: 'litres', cost: 120, min_stock: 5 }, { item: 'biscuits', qty: 30, unit: 'packets', cost: 18, min_stock: 10 }],
    transactions: [{ id: 1, type: 'Sale', detail: '5 kg rice to Ravi', amount: 300, paid: 200 }, { id: 2, type: 'Purchase', detail: '20 kg sugar', amount: 700, paid: 700 }, { id: 3, type: 'Expense', detail: 'electricity', amount: 150, paid: 150 }],
    products: [
        { id: 1, name: 'Rice', variant_name: 'Basmati', category: 'Groceries', brand: 'India Gate', selling_price: 40, selling_price_unit: 'kg', mrp: 43, cost_price: 34, stock_qty: 27, min_stock: 15, gst_percent: 5, hsn_code: '1006', supplier: 'Das Wholesale', barcode: '890100007919', active: true, status: 'Low stock', created_at: '2026-11-29 16:10:38', updated_at: '2026-11-29 16:10:38' },
        { id: 2, name: 'Rice', variant_name: 'Sona Masoori', category: 'Groceries', brand: 'Fortune', selling_price: 48, selling_price_unit: 'kg', mrp: 52, cost_price: 41, stock_qty: 44, min_stock: 20, gst_percent: 5, hsn_code: '1006', supplier: 'Utkal Suppliers', barcode: '890100015838', active: true, status: 'In stock', created_at: '2026-11-29 16:10:40', updated_at: '2026-11-29 16:10:40' },
        { id: 3, name: 'Wheat flour', variant_name: 'Atta', category: 'Groceries', brand: 'Aashirvaad', selling_price: 38, selling_price_unit: 'kg', mrp: 41, cost_price: 32, stock_qty: 61, min_stock: 25, gst_percent: 5, hsn_code: '1101', supplier: 'Kumar Agencies', barcode: '890100023757', active: true, status: 'In stock', created_at: '2026-11-29 16:10:41', updated_at: '2026-11-29 16:10:41' },
        { id: 4, name: 'Sugar', variant_name: 'Fine', category: 'Groceries', brand: 'Madhur', selling_price: 44, selling_price_unit: 'kg', mrp: 48, cost_price: 37, stock_qty: 78, min_stock: 10, gst_percent: 5, hsn_code: '1701', supplier: 'Odisha Mart', barcode: '890100031676', active: true, status: 'In stock', created_at: '2026-11-29 16:11:42', updated_at: '2026-11-29 16:11:42' },
        { id: 5, name: 'Salt', variant_name: 'Iodised', category: 'Groceries', brand: 'Tata', selling_price: 22, selling_price_unit: 'kg', mrp: 24, cost_price: 19, stock_qty: 95, min_stock: 15, gst_percent: 5, hsn_code: '2501', supplier: 'Sharma Traders', barcode: '890100039595', active: true, status: 'In stock', created_at: '2026-11-29 16:11:43', updated_at: '2026-11-29 16:11:43' },
        { id: 6, name: 'Cooking oil', variant_name: 'Sunflower', category: 'Groceries', brand: 'Fortune', selling_price: 130, selling_price_unit: 'litre', mrp: 140, cost_price: 110, stock_qty: 22, min_stock: 20, gst_percent: 5, hsn_code: '1512', supplier: 'Das Wholesale', barcode: '890100047514', active: true, status: 'Low stock', created_at: '2026-11-29 16:11:44', updated_at: '2026-11-29 16:11:44' },
        { id: 7, name: 'Cooking oil', variant_name: 'Mustard', category: 'Groceries', brand: 'Patanjali', selling_price: 160, selling_price_unit: 'litre', mrp: 173, cost_price: 136, stock_qty: 39, min_stock: 25, gst_percent: 5, hsn_code: '1514', supplier: 'Utkal Suppliers', barcode: '890100055433', active: true, status: 'Low stock', created_at: '2026-11-29 16:11:45', updated_at: '2026-11-29 16:11:45' },
        { id: 8, name: 'Toor dal', variant_name: 'Unpolished', category: 'Groceries', brand: 'Tata Sampann', selling_price: 120, selling_price_unit: 'kg', mrp: 130, cost_price: 102, stock_qty: 56, min_stock: 10, gst_percent: 5, hsn_code: '0713', supplier: 'Kumar Agencies', barcode: '890100063352', active: true, status: 'In stock', created_at: '2026-11-29 16:12:46', updated_at: '2026-11-29 16:12:46' },
        { id: 9, name: 'Moong dal', variant_name: 'Split', category: 'Groceries', brand: 'Tata Sampann', selling_price: 110, selling_price_unit: 'kg', mrp: 119, cost_price: 94, stock_qty: 73, min_stock: 15, gst_percent: 5, hsn_code: '0713', supplier: 'Odisha Mart', barcode: '890100071271', active: true, status: 'In stock', created_at: '2026-11-29 16:12:47', updated_at: '2026-11-29 16:12:47' },
        { id: 10, name: 'Tea', variant_name: 'Leaf', category: 'Groceries', brand: 'Tata Tea', selling_price: 320, selling_price_unit: 'kg', mrp: 346, cost_price: 272, stock_qty: 90, min_stock: 20, gst_percent: 5, hsn_code: '0902', supplier: 'Sharma Traders', barcode: '890100079190', active: true, status: 'In stock', created_at: '2026-11-29 16:12:48', updated_at: '2026-11-29 16:12:48' },
        { id: 11, name: 'Biscuits', variant_name: 'Glucose', category: 'Snacks', brand: 'Parle', selling_price: 10, selling_price_unit: 'packet', mrp: 12, cost_price: 8, stock_qty: 17, min_stock: 25, gst_percent: 12, hsn_code: '1905', supplier: 'Das Wholesale', barcode: '890100087109', active: true, status: 'Low stock', created_at: '2026-11-29 16:12:49', updated_at: '2026-11-29 16:12:49' },
        { id: 12, name: 'Bread', variant_name: 'Sandwich', category: 'Bakery', brand: 'Modern', selling_price: 45, selling_price_unit: 'packet', mrp: 49, cost_price: 38, stock_qty: 34, min_stock: 10, gst_percent: 5, hsn_code: '1905', supplier: 'Utkal Suppliers', barcode: '890100095028', active: true, status: 'In stock', created_at: '2026-11-29 16:13:50', updated_at: '2026-11-29 16:13:50' },
        { id: 13, name: 'Soap', variant_name: 'Bath', category: 'Household', brand: 'Lux', selling_price: 35, selling_price_unit: 'piece', mrp: 38, cost_price: 30, stock_qty: 51, min_stock: 15, gst_percent: 12, hsn_code: '3401', supplier: 'Kumar Agencies', barcode: '890100102947', active: true, status: 'In stock', created_at: '2026-11-29 16:13:51', updated_at: '2026-11-29 16:13:51' },
        { id: 14, name: 'Milk', variant_name: 'Full cream', category: 'Dairy', brand: 'Amul', selling_price: 56, selling_price_unit: 'litre', mrp: 60, cost_price: 48, stock_qty: 68, min_stock: 20, gst_percent: 0, hsn_code: '0401', supplier: 'Odisha Mart', barcode: '890100110866', active: true, status: 'In stock', created_at: '2026-11-29 16:13:52', updated_at: '2026-11-29 16:13:52' },
        { id: 15, name: 'Curd', variant_name: 'Fresh', category: 'Dairy', brand: 'Mother Dairy', selling_price: 70, selling_price_unit: 'kg', mrp: 76, cost_price: 60, stock_qty: 85, min_stock: 25, gst_percent: 0, hsn_code: '0403', supplier: 'Sharma Traders', barcode: '890100118785', active: true, status: 'In stock', created_at: '2026-11-29 16:13:53', updated_at: '2026-11-29 16:13:53' },
        { id: 16, name: 'Butter', variant_name: 'Salted', category: 'Dairy', brand: 'Amul', selling_price: 58, selling_price_unit: 'packet', mrp: 63, cost_price: 49, stock_qty: 12, min_stock: 10, gst_percent: 12, hsn_code: '0405', supplier: 'Das Wholesale', barcode: '890100126704', active: true, status: 'Low stock', created_at: '2026-11-29 16:14:54', updated_at: '2026-11-29 16:14:54' },
        { id: 17, name: 'Ghee', variant_name: 'Pure', category: 'Dairy', brand: 'Amul', selling_price: 620, selling_price_unit: 'kg', mrp: 670, cost_price: 527, stock_qty: 29, min_stock: 15, gst_percent: 12, hsn_code: '0405', supplier: 'Utkal Suppliers', barcode: '890100134623', active: true, status: 'Low stock', created_at: '2026-11-29 16:14:55', updated_at: '2026-11-29 16:14:55' },
        { id: 18, name: 'Paneer', variant_name: 'Fresh', category: 'Dairy', brand: 'Local', selling_price: 380, selling_price_unit: 'kg', mrp: 410, cost_price: 323, stock_qty: 46, min_stock: 20, gst_percent: 5, hsn_code: '0406', supplier: 'Kumar Agencies', barcode: '890100142542', active: true, status: 'In stock', created_at: '2026-11-29 16:14:56', updated_at: '2026-11-29 16:14:56' },
        { id: 19, name: 'Eggs', variant_name: 'Farm', category: 'Dairy', brand: 'Local', selling_price: 84, selling_price_unit: 'dozen', mrp: 91, cost_price: 71, stock_qty: 63, min_stock: 25, gst_percent: 0, hsn_code: '0407', supplier: 'Odisha Mart', barcode: '890100150461', active: true, status: 'In stock', created_at: '2026-11-29 16:14:57', updated_at: '2026-11-29 16:14:57' },
        { id: 20, name: 'Potato', variant_name: 'Local', category: 'Vegetables', brand: 'Local', selling_price: 30, selling_price_unit: 'kg', mrp: 32, cost_price: 26, stock_qty: 80, min_stock: 10, gst_percent: 0, hsn_code: '0701', supplier: 'Sharma Traders', barcode: '890100158380', active: true, status: 'In stock', created_at: '2026-11-29 16:15:58', updated_at: '2026-11-29 16:15:58' },
        { id: 21, name: 'Onion', variant_name: 'Red', category: 'Vegetables', brand: 'Local', selling_price: 35, selling_price_unit: 'kg', mrp: 38, cost_price: 30, stock_qty: 97, min_stock: 15, gst_percent: 0, hsn_code: '0703', supplier: 'Das Wholesale', barcode: '890100166299', active: true, status: 'In stock', created_at: '2026-11-29 16:15:59', updated_at: '2026-11-29 16:15:59' },
        { id: 22, name: 'Tomato', variant_name: 'Hybrid', category: 'Vegetables', brand: 'Local', selling_price: 40, selling_price_unit: 'kg', mrp: 43, cost_price: 34, stock_qty: 24, min_stock: 20, gst_percent: 0, hsn_code: '0702', supplier: 'Utkal Suppliers', barcode: '890100174218', active: true, status: 'Low stock', created_at: '2026-11-29 16:15:00', updated_at: '2026-11-29 16:15:00' },
        { id: 23, name: 'Turmeric', variant_name: 'Powder', category: 'Spices', brand: 'Everest', selling_price: 240, selling_price_unit: 'kg', mrp: 259, cost_price: 204, stock_qty: 41, min_stock: 25, gst_percent: 5, hsn_code: '0910', supplier: 'Kumar Agencies', barcode: '890100182137', active: true, status: 'Low stock', created_at: '2026-11-29 16:15:01', updated_at: '2026-11-29 16:15:01' },
        { id: 24, name: 'Red chilli', variant_name: 'Powder', category: 'Spices', brand: 'MDH', selling_price: 360, selling_price_unit: 'kg', mrp: 389, cost_price: 306, stock_qty: 58, min_stock: 10, gst_percent: 5, hsn_code: '0904', supplier: 'Odisha Mart', barcode: '890100190056', active: true, status: 'In stock', created_at: '2026-11-29 16:16:02', updated_at: '2026-11-29 16:16:02' },
        { id: 25, name: 'Coriander', variant_name: 'Powder', category: 'Spices', brand: 'Catch', selling_price: 200, selling_price_unit: 'kg', mrp: 216, cost_price: 170, stock_qty: 75, min_stock: 15, gst_percent: 5, hsn_code: '0909', supplier: 'Sharma Traders', barcode: '890100197975', active: true, status: 'In stock', created_at: '2026-11-29 16:16:03', updated_at: '2026-11-29 16:16:03' }
    ]
};
const $ = id => document.getElementById(id);
const PROCESS_URL = 'http://127.0.0.1:5000/process';

/* [label, what to say after "view", optional question when the backend needs a name] */
const VIEWS = [
    ['All products', 'show all products'],
    ['Available products', 'show available products'],
    ['Purchase history', 'show purchase history'],
    ['Stock movement', 'show stock movement'],
    ['Stock movement summary', 'show stock movement summary'],
    ['All customers', 'show all customers'],
    ['Customers with udhaar', 'show customers with udhaar'],
    ['Customers above amount', 'show customers with udhaar above amount'],
    ['Expenses', 'show expenses'],
    ['Expense summary', 'show expense summary'],
    ['Daily metrics', 'show daily metrics'],
    ['Predict restock', 'predict restock'],
    ['Old stock', 'show old stock'],
    ['Product purchase history', 'purchase history of a product', 'Which product?'],
    ['Customer purchase history', 'purchase history of a customer', 'Which customer?']
];
let demo = false;
let cur = null;
let seq = 0;
let rows = [];
const pretty = s => String(s).replace(/_/g, ' ');

/* send one sentence to the backend, return its "result" */
async function ask(transcript, speak = false) {
    const res = await fetch(PROCESS_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript: transcript, speak: speak })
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

/* "view" (opens the VIEW menu) then the phrase. The server keeps a conversation state in
   state.json, so if the first "view" is taken as an answer to an old question it resets
   that state and the second "view" works. */
async function runView(phrase, question) {
    let r = await ask('view');
    if (r.state !== 'VIEW')
        r = await ask('view');
    if (r.state !== 'VIEW')
        throw new Error(r.message || 'The backend did not open the view menu');
    r = await ask(phrase);
    if (r.success && r.state && question) { // backend wants a product / customer name
        const name = prompt(question);
        if (!name)
            throw new Error('Cancelled');
        r = await ask(name);
    }
    return r;
}

/* any shape -> list of dictionaries */
function normalize(d) {
    if (d && !Array.isArray(d) && typeof d === 'object')
        d = Array.isArray(d.rows) ? d.rows : Array.isArray(d.data) ? d.data : Array.isArray(d.result) ? d.result : [d];
    if (Array.isArray(d) && d.length && Array.isArray(d[0]))
        d = d.map(r => Object.fromEntries(r.map((v, i) => ['Column ' + (i + 1), v])));
    return d;
}

function note() {
    const n = $('tnote');
    n.hidden = !demo;
    if (demo)
        n.textContent = 'Backend not reachable, so sample data is shown. Start app.py (python app.py) and make sure CORS is enabled.';
}

function state(msg, bad) {
    const s = $('tstate');
    s.textContent = msg;
    s.className = 'tstate' + (bad ? ' bad' : '');
    s.hidden = false;
    $('ttable').hidden = true;
    $('tfwrap').hidden = true;
    $('tcount').textContent = '';
}

function cell(td, v) {
    if (v === null || v === undefined || v === '') {
        td.textContent = '—';
        td.className = 'nil';
    }
    else if (typeof v === 'number') {
        td.textContent = v.toLocaleString('en-IN');
        td.className = 'num';
    }
    else if (typeof v === 'boolean')
        td.textContent = v ? 'Yes' : 'No';
    else if (typeof v === 'object')
        td.textContent = JSON.stringify(v);
    else
        td.textContent = String(v);
}

function draw(data) {
    if (!Array.isArray(data) || !data.length)
        return state('This table has no rows yet.');
    rows = data;
    const MAX = 1000;
    const list = data.slice(0, MAX);
    const cols = [];
    list.forEach(r => {
        if (r && typeof r === 'object')
            Object.keys(r).forEach(k => {
                if (!cols.includes(k))
                    cols.push(k);
            });
    });
    if (!cols.length)
        return state('This table has no readable columns.', true);
    const hr = document.createElement('tr');
    cols.forEach(c => {
        const th = document.createElement('th');
        th.textContent = pretty(c);
        hr.appendChild(th);
    });
    $('thead').replaceChildren(hr);
    const frag = document.createDocumentFragment();
    list.forEach(r => {
        const tr = document.createElement('tr');
        cols.forEach(c => cell(tr.appendChild(document.createElement('td')), r ? r[c] : undefined));
        frag.appendChild(tr);
    });
    $('tbody').replaceChildren(frag);
    $('tstate').hidden = true;
    $('ttable').hidden = false;
    $('tfwrap').hidden = false;
    $('tfilter').value = '';
    $('tcount').textContent = data.length > MAX ? 'Showing first ' + MAX + ' of ' + data.length + ' rows' : data.length + (data.length === 1 ? ' row' : ' rows');
}

async function pick(label, scroll) {
    cur = label;
    const my = ++seq;
    const v = VIEWS.find(x => x[0] === label);
    document.querySelectorAll('#tnames button').forEach(b => b.setAttribute('aria-current', b.dataset.n === label ? 'true' : 'false'));
    $('ttitle').textContent = label;
    state('Loading…');
    if (scroll && matchMedia('(max-width:859px)').matches) {
        $('tmain').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    try {
        const r = await runView(v[1], v[2]);
        if (my !== seq)
            return;
        demo = false;
        note();
        if (r.data !== undefined && r.data !== null)
            draw(normalize(r.data));
        else
            state(r.message || 'The backend returned no table.', !r.success);
    }
    catch (e) {
        if (my !== seq)
            return;
        if (e instanceof TypeError) { // network error: backend is not running
            demo = true;
            note();
            if (label === 'All products')
                return draw(DEMO.products);
            return state('Cannot reach the backend at ' + PROCESS_URL + '. Start app.py first.', true);
        }
        state(e.message === 'Cancelled' ? 'Cancelled.' : 'Could not load this table (' + e.message + ').', e.message !== 'Cancelled');
    }
}

function init() {
    const box = $('tnames');
    box.replaceChildren();
    VIEWS.forEach(v => {
        const b = document.createElement('button');
        b.type = 'button';
        b.dataset.n = v[0];
        b.textContent = v[0];
        b.setAttribute('aria-current', v[0] === cur ? 'true' : 'false');
        box.appendChild(b);
    });
    note();
    /* a table the voice page / ledger page saved for us (e.g. after "view all products") */
    let saved = null;
    try {
        saved = JSON.parse(sessionStorage.getItem('aurora.lastResult'));
        sessionStorage.removeItem('aurora.lastResult');
    }
    catch (e) {
    }
    if (saved && saved.data) {
        showResult(saved.data, saved.title);
    }
    else if (cur) {
        pick(cur, false);
    }
    else {
        $('ttitle').textContent = 'Table';
        state('Select a table on the left.');
    }
}
$('tnames').addEventListener('click', e => {
    const b = e.target.closest('button');
    if (b)
        pick(b.dataset.n, true);
});
$('trefresh').addEventListener('click', init);
$('tfilter').addEventListener('input', e => {
    const t = e.target.value.trim().toLowerCase();
    let n = 0;
    $('tbody').querySelectorAll('tr').forEach(tr => {
        const hit = !t || tr.textContent.toLowerCase().includes(t);
        tr.hidden = !hit;
        if (hit)
            n++;
    });
    $('tcount').textContent = t ? n + ' matching rows' : rows.length + (rows.length === 1 ? ' row' : ' rows');
});

/* Show any result (list of dictionaries, {rows|data|result:[..]}, one dictionary, or text). */
function showResult(data, title) {
    seq++; // cancel any table that is still loading
    if (typeof data === 'string')
        return state(data);
    cur = null; // no sidebar item is selected now
    document.querySelectorAll('#tnames button').forEach(b => b.setAttribute('aria-current', 'false'));
    $('ttitle').textContent = title || 'Result';
    draw(normalize(data));
    if (matchMedia('(max-width:859px)').matches)
        $('tmain').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* Send ONE sentence to the backend and show the answer (the backend keeps its own
   menu/action/view conversation state). Call it from your mic / voice code. */
async function processTranscript(transcript, speak = false) {
    state('Processing…');
    try {
        const r = await ask(transcript, speak);
        if (r.data !== undefined && r.data !== null)
            showResult(r.data, transcript);
        else
            state(r.message || 'Done.', !r.success);
        return r;
    }
    catch (error) {
        console.error('API Error:', error.message);
        state('Error: ' + error.message, true);
    }
}
window.AuroraTables = { showResult, processTranscript };

init();

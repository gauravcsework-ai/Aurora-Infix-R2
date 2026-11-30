/* Dictionary page (new). Data: [English, Hindi, Odia] */
const D = {
    'Groceries': [['Rice', 'चावल', 'ଚାଉଳ'], ['Wheat flour', 'आटा', 'ଅଟା'], ['Sugar', 'चीनी', 'ଚିନି'], ['Salt', 'नमक', 'ଲୁଣ'], ['Cooking oil', 'तेल', 'ତେଲ'], ['Lentils (dal)', 'दाल', 'ଡାଲି'], ['Tea', 'चाय', 'ଚା'], ['Biscuits', 'बिस्कुट', 'ବିସ୍କୁଟ'], ['Bread', 'ब्रेड', 'ପାଉଁରୁଟି'], ['Soap', 'साबुन', 'ସାବୁନ']],
    'Dairy and eggs': [['Milk', 'दूध', 'ଦୁଧ'], ['Curd', 'दही', 'ଦହି'], ['Butter', 'मक्खन', 'ମାଖନ'], ['Ghee', 'घी', 'ଘିଅ'], ['Paneer', 'पनीर', 'ପନିର'], ['Egg', 'अंडा', 'ଅଣ୍ଡା']],
    'Vegetables': [['Potato', 'आलू', 'ଆଳୁ'], ['Onion', 'प्याज़', 'ପିଆଜ'], ['Tomato', 'टमाटर', 'ଟମାଟୋ'], ['Brinjal', 'बैंगन', 'ବାଇଗଣ'], ['Cabbage', 'पत्ता गोभी', 'ବନ୍ଧାକୋବି'], ['Cauliflower', 'फूलगोभी', 'ଫୁଲକୋବି'], ['Carrot', 'गाजर', 'ଗାଜର'], ['Spinach', 'पालक', 'ପାଳଙ୍ଗ'], ['Okra', 'भिंडी', 'ଭେଣ୍ଡି'], ['Pumpkin', 'कद्दू', 'କଖାରୁ']],
    'Fruits': [['Banana', 'केला', 'କଦଳୀ'], ['Apple', 'सेब', 'ଆପଲ'], ['Mango', 'आम', 'ଆମ୍ବ'], ['Orange', 'संतरा', 'କମଳା'], ['Grapes', 'अंगूर', 'ଅଙ୍ଗୁର'], ['Papaya', 'पपीता', 'ପପାଇ'], ['Coconut', 'नारियल', 'ନଡ଼ିଆ'], ['Lemon', 'नींबू', 'ଲେମ୍ବୁ']],
    'Spices': [['Turmeric', 'हल्दी', 'ହଳଦୀ'], ['Chilli', 'मिर्च', 'ଲଙ୍କା'], ['Cumin', 'जीरा', 'ଜିରା'], ['Mustard', 'सरसों', 'ସୋରିଷ'], ['Coriander', 'धनिया', 'ଧନିଆ'], ['Ginger', 'अदरक', 'ଅଦା'], ['Garlic', 'लहसुन', 'ରସୁଣ'], ['Black pepper', 'काली मिर्च', 'ଗୋଲମରିଚ']],
    'Business terms': [['Sale', 'बिक्री', 'ବିକ୍ରୟ'], ['Purchase', 'खरीद', 'କ୍ରୟ'], ['Expense', 'खर्च', 'ଖର୍ଚ୍ଚ'], ['Profit', 'मुनाफ़ा', 'ଲାଭ'], ['Loss', 'नुकसान', 'କ୍ଷତି'], ['Credit (udhar)', 'उधार', 'ଉଧାର'], ['Stock', 'स्टॉक', 'ଷ୍ଟକ୍'], ['Customer', 'ग्राहक', 'ଗ୍ରାହକ'], ['Bill', 'बिल', 'ବିଲ୍'], ['Discount', 'छूट', 'ଛାଡ଼']],
    'Units': [['Kilogram', 'किलो', 'କିଲୋ'], ['Gram', 'ग्राम', 'ଗ୍ରାମ'], ['Litre', 'लीटर', 'ଲିଟର'], ['Packet', 'पैकेट', 'ପ୍ୟାକେଟ୍'], ['Dozen', 'दर्जन', 'ଡଜନ'], ['Piece', 'टुकड़ा', 'ଖଣ୍ଡ'], ['Bag', 'थैला', 'ଥଳି']],
    'Voice phrases': [['Sold 5 kg rice to Ravi', 'रवि को 5 किलो चावल बेचा', 'ରବିଙ୍କୁ ୫ କିଲୋ ଚାଉଳ ବିକ୍ରି କଲି'], ['Bought 10 kg sugar', '10 किलो चीनी खरीदी', '୧୦ କିଲୋ ଚିନି କିଣିଲି'], ['He will pay later', 'वह बाद में देगा', 'ସେ ପରେ ଦେବ'], ['How much stock is left?', 'कितना स्टॉक बचा है?', 'କେତେ ଷ୍ଟକ୍ ବଳିଛି?'], ['What is today’s profit?', 'आज का मुनाफ़ा कितना है?', 'ଆଜିର ଲାଭ କେତେ?']]
};
const $ = id => document.getElementById(id);
const list = $('dlist');
const body = $('dbody');
const tbl = $('dtable');
const empty = $('dempty');
const title = $('dtitle');
const main = $('dmain');
const q = $('dq');
let cur = null;
const row = r => '<tr class="row-in">' + r.map(c => '<td>' + c + '</td>').join('') + '</tr>';

function show(name, rows, msg) {
    title.textContent = name;
    if (rows.length) {
        body.innerHTML = rows.map(row).join('');
        tbl.hidden = false;
        empty.hidden = true;
    }
    else {
        body.innerHTML = '';
        tbl.hidden = true;
        empty.hidden = false;
        empty.textContent = msg;
    }
}

function pick(name, scroll) {
    cur = name;
    q.value = '';
    list.querySelectorAll('button').forEach(b => b.setAttribute('aria-current', b.dataset.n === name ? 'true' : 'false'));
    show(name, D[name]);
    if (scroll && matchMedia('(max-width:859px)').matches) {
        main.scrollIntoView({ behavior: 'smooth', block: 'start' });
        main.focus({ preventScroll: true });
    }
}
list.innerHTML = Object.keys(D).map(n => '<button type="button" data-n="' + n + '" aria-current="false">' + n + '<small>' + D[n].length + '</small></button>').join('');
list.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (b)
        pick(b.dataset.n, true);
});
q.addEventListener('input', () => {
    const t = q.value.trim().toLowerCase();
    if (!t) {
        cur ? pick(cur, false) : show('Dictionary', [], 'Select a name on the left to open its dictionary.');
        return;
    }
    list.querySelectorAll('button').forEach(b => b.setAttribute('aria-current', 'false'));
    const hits = [];
    for (const n in D)
        D[n].forEach(r => {
            if (r.some(c => c.toLowerCase().includes(t)))
                hits.push(r);
        });
    show('Search results', hits, 'No words found for “' + q.value.trim() + '”.');
});

/* Slim overlay scrollbar: no gutter, no track, only a gradient thumb flush with the right edge.
   Wheel, keyboard and touch scrolling still work normally; the thumb can be dragged. */
(function () {
    if (matchMedia('(pointer:coarse)').matches)
        return; // phones/tablets already use overlay bars
    const root = document.documentElement;
    const th = document.createElement('div');
    th.className = 'sb-thumb';
    th.setAttribute('aria-hidden', 'true');
    document.body.appendChild(th);
    root.classList.add('sb-on');
    let drag = null;
    function metrics() {
        const vh = innerHeight;
        const total = root.scrollHeight;
        const h = Math.max(48, vh * vh / total);
        return { vh, total, h, max: vh - h };
    }
    function update() {
        const m = metrics();
        if (root.classList.contains('panel-open') || m.total <= m.vh + 1) {
            th.style.display = 'none';
            return;
        }
        const y = m.max * (scrollY / (m.total - m.vh));
        th.style.display = 'block';
        th.style.height = m.h + 'px';
        th.style.transform = 'translateY(' + Math.max(0, Math.min(m.max, y)) + 'px)';
    }
    th.addEventListener('pointerdown', e => {
        e.preventDefault();
        th.setPointerCapture(e.pointerId);
        drag = { y: e.clientY, top: scrollY };
        th.classList.add('drag');
    });
    th.addEventListener('pointermove', e => {
        if (!drag)
            return;
        const m = metrics();
        scrollTo({ top: drag.top + (e.clientY - drag.y) * (m.total - m.vh) / m.max, behavior: 'instant' });
    });
    const end = () => {
        drag = null;
        th.classList.remove('drag');
    };
    th.addEventListener('pointerup', end);
    th.addEventListener('pointercancel', end);
    addEventListener('scroll', update, { passive: true });
    addEventListener('resize', update);
    addEventListener('load', update);
    if ('ResizeObserver' in window)
        new ResizeObserver(update).observe(document.body);
    if ('MutationObserver' in window)
        new MutationObserver(update).observe(root, { attributes: true, attributeFilter: ['class'] });
    update();
})();

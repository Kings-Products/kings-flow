/* A map of boxes and lines. Positions come with the page; this moves them when folds are opened,
   boxes are hidden or the room changes, with the same arithmetic, and shows what a line says.

   A script of the page changes a map through its root, `.yf-map`:
   - set `hidden` on the boxes (`.yf-node`) to leave out, with their lines;
   - add or remove the class `yf-weak-shown` to show or hide the weak links (the button of the
     legend does the same);
   - then dispatch the event `yf:layout` on the root to place everything again;
   - dispatch `yf:close` on the root to close what a line opened. */
(function () {
  'use strict';
  const $ = (s, r) => r.querySelector(s);
  const $$ = (s, r) => [...r.querySelectorAll(s)];
  const TOP = 45, GAP = 8, BOTTOM = 24, MIDDLE = 17.15, WIDTH = 1070, NARROWEST = 900;
  const maps = $$('[data-yf-map]:not(.is-drawn)', document);
  if (!maps.length) return;
  const card = document.createElement('div');
  card.className = 'yf-map-card';
  card.hidden = true;
  card.setAttribute('role', 'dialog');
  let picked = [], origin = null;
  /* the box under the pointer or the focus, of each map */
  const heated = new WeakMap();
  /* lines that open the same element of the page are one line to the reader */
  const opened = (wire) => wire.dataset.said || wire.dataset.w;

  /* The horizontal positions of a line in a drawing narrower than the one the page was made for:
     the columns have moved, so each end goes to the side of its column it was on. */
  function across(draw, wire, x1, c1, c2, x2) {
    const unit = WIDTH / draw.clientWidth;
    const columns = [wire.dataset.a, wire.dataset.b]
      .map((id) => $(`.yf-node[data-node="${id}"]`, draw).closest('.yf-mcol'));
    const ends = [x1, x2].map((x, i) => {
      const column = columns[i];
      const from = parseFloat(column.style.getPropertyValue('--yf-left')) * WIDTH / 100;
      const to = from + parseFloat(column.style.getPropertyValue('--yf-width')) * WIDTH / 100;
      const right = Math.abs(x - to) < Math.abs(x - from);
      return { right, x: (column.offsetLeft + (right ? column.offsetWidth : 0)) * unit };
    });
    const [a, b] = ends;
    const end = b.x + (b.right ? 3 : -3);
    if (columns[0] !== columns[1]) {
      const half = (end - a.x) / 2;
      return [a.x, a.x + half, end - half, end];
    }
    /* a line inside a column leaves it, without leaving the drawing */
    const room = (a.right ? WIDTH - a.x : a.x) - 2;
    const out = Math.sign(c1 - x1) * Math.min(Math.abs(c1 - x1), room);
    return [a.x, a.x + out, end + out, end];
  }

  function layout(map) {
    const draw = $('.yf-map-draw', map);
    const columns = $$('.yf-mcol', draw).map((column) => {
      const nodes = $$('.yf-node', column).filter((n) => !n.hidden);
      column.hidden = !nodes.length;
      return nodes.map((node) => {
        const set = Number(node.dataset.h);
        const open = $('details[open]', node);
        node.style.height = open ? 'auto' : `${set}px`;
        /* letters wider than the height was counted for wrap into more lines; a box the page
           styles to show what passes its edge cuts nothing and keeps its height. The box is
           measured without what the sheet of the map lets out of a focused one. */
        node.classList.add('yf-sizing');
        const grown = !open && node.scrollHeight > node.clientHeight + 1
          && getComputedStyle(node).overflowY !== 'visible';
        node.classList.remove('yf-sizing');
        if (grown) node.style.height = 'auto';
        return { node, height: open || grown ? node.offsetHeight || set : set };
      });
    }).filter((c) => c.length);
    const inner = Math.max(0, ...columns.map((c) => c.reduce((sum, n) => sum + n.height, 0) + GAP * (c.length - 1)));
    const tops = {};
    columns.forEach((nodes) => {
      const free = inner - nodes.reduce((sum, n) => sum + n.height, 0) - GAP * (nodes.length - 1);
      let y = TOP + free / (2 * nodes.length);
      nodes.forEach(({ node, height }) => {
        node.style.top = `${y}px`;
        tops[node.dataset.node] = y;
        y += height + GAP + free / nodes.length;
      });
    });
    const total = TOP + inner + BOTTOM;
    draw.style.height = `${total}px`;
    const svg = $('.yf-wires', draw);
    svg.setAttribute('viewBox', `0 0 ${WIDTH} ${total}`);
    $$('.yf-wire', svg).forEach((wire) => {
      const a = tops[wire.dataset.a], b = tops[wire.dataset.b];
      wire.toggleAttribute('hidden', a === undefined || b === undefined);
      if (a === undefined || b === undefined) return;
      let [x1, c1, c2, x2, head] = wire.dataset.x.split(' ').map(Number);
      if (draw.clientWidth && draw.clientWidth < NARROWEST) [x1, c1, c2, x2] = across(draw, wire, x1, c1, c2, x2);
      const [da, db] = wire.dataset.o.split(' ').map(Number);
      const y1 = a + MIDDLE + da, y2 = b + MIDDLE + db;
      $$('.yf-hit, .yf-ink', wire).forEach((p) => p.setAttribute('d', `M${x1} ${y1}C${c1} ${y1} ${c2} ${y2} ${x2} ${y2}`));
      const tip = $('.yf-tip', wire);
      if (tip) tip.setAttribute('d', `M${x2 - 6 * head} ${y2 - 4}L${x2} ${y2}L${x2 - 6 * head} ${y2 + 4}`);
    });
  }

  /* the lines of the box under the pointer or the focus stand out, its weak links included */
  function heat(map, node) {
    const near = new Set([node]);
    $$('.yf-wire', map).forEach((wire) => {
      const on = node !== null && (wire.dataset.a === node || wire.dataset.b === node);
      if (on) near.add(wire.dataset.a).add(wire.dataset.b);
      const chosen = picked.includes(opened(wire));
      wire.classList.toggle('yf-on', on || chosen);
      wire.classList.toggle('yf-off', !on && !chosen && (node !== null || picked.length > 0));
    });
    $$('.yf-node', map).forEach((n) => {
      n.classList.toggle('yf-dim', node !== null && !near.has(n.dataset.node));
      n.classList.toggle('yf-hot', n.dataset.node === node);
    });
  }
  const paint = () => maps.forEach((map) => heat(map, heated.get(map) || null));

  function close(restore) {
    if (card.hidden) return;
    card.hidden = true;
    picked = [];
    paint();
    if (restore && origin) origin.focus();
  }
  function show(map, wires, from) {
    origin = from;
    picked = wires.map(opened);
    card.textContent = '';
    card.setAttribute('aria-label', map.dataset.dialog);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'yf-btn';
    button.textContent = map.dataset.close;
    button.addEventListener('click', () => close(true));
    card.append(button);
    const entries = new Set(wires
      .map((w) => document.getElementById(w.dataset.said || '') || document.getElementById(w.dataset.w))
      .filter(Boolean));
    if (entries.size > 1) {
      const count = document.createElement('p');
      count.className = 'yf-map-count';
      count.textContent = map.dataset.lines.replace('{count}', entries.size);
      card.append(count);
    }
    entries.forEach((said) => {
      const entry = (said.content || said).cloneNode(true);
      if (entry.removeAttribute) entry.removeAttribute('id');
      card.append(entry);
    });
    /* inside the map, so that it takes the theme set around the drawing */
    map.append(card);
    card.hidden = false;
    card.scrollTop = 0;
    paint();
    button.focus();
  }

  maps.forEach((map) => {
    map.classList.add('is-drawn');
    const svg = $('.yf-wires', map);
    const set = (node) => {
      if (node === (heated.get(map) || null)) return;
      heated.set(map, node);
      heat(map, node);
    };
    map.addEventListener('pointerover', (event) => {
      if (event.pointerType === 'touch') return;
      const node = event.target.closest('.yf-node');
      set(node ? node.dataset.node : null);
    });
    map.addEventListener('pointerleave', () => set(null));
    map.addEventListener('focusin', (event) => {
      const node = event.target.closest('.yf-node');
      if (node) set(node.dataset.node);
    });
    map.addEventListener('focusout', () => set(null));
    $$('.yf-node details', map).forEach((d) => d.addEventListener('toggle', () => layout(map)));
    const toggle = $('[data-yf-weak]', map);
    const pressed = () => toggle && toggle.setAttribute('aria-pressed', String(map.classList.contains('yf-weak-shown')));
    $$('.yf-legend .yf-drawn, [data-yf-weak]', map).forEach((e) => { e.hidden = false; });
    if (toggle) toggle.addEventListener('click', () => { map.classList.toggle('yf-weak-shown'); pressed(); });
    /* a tap does not focus everywhere, and ends the hover before it */
    map.addEventListener('click', (event) => {
      const node = event.target.closest('.yf-node[tabindex]');
      if (!node) return;
      node.focus({ preventScroll: true });
      set(node.dataset.node);
    });
    map.addEventListener('yf:layout', () => { pressed(); layout(map); });
    map.addEventListener('yf:close', () => close(false));
    /* only a script makes a line open something, so only then is it announced as a button */
    $$('.yf-wire', svg).forEach((wire) => {
      wire.setAttribute('role', 'button');
      wire.setAttribute('aria-haspopup', 'dialog');
      if (!wire.hasAttribute('href')) wire.setAttribute('tabindex', '0');
    });
    svg.addEventListener('click', (event) => {
      const wire = event.target.closest('.yf-wire');
      if (!wire) return;
      /* a modified click on a link stays the browser's: new tab, new window, download */
      const modified = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
      if (modified && wire.hasAttribute('href')) return;
      event.preventDefault();
      /* a click from the keyboard has no point: it means this line. One from the pointer shows
         every line that passes under it, so that none is covered by another. */
      const under = event.detail ? document.elementsFromPoint(event.clientX, event.clientY) : [];
      const found = under.map((e) => e.closest('.yf-wire')).filter((w) => w && svg.contains(w));
      show(map, [...new Set([wire, ...found])], wire);
    });
    svg.addEventListener('keydown', (event) => {
      const wire = event.target.closest('.yf-wire');
      /* Enter on a link already arrives as a click */
      if (!wire || (event.key !== ' ' && (event.key !== 'Enter' || wire.hasAttribute('href')))) return;
      event.preventDefault();
      show(map, [wire], wire);
    });
    layout(map);
    /* a font that arrives later may wrap a title into another line */
    document.fonts.ready.then(() => layout(map));
    /* the boxes are placed again when the room changes: names and files wrap differently */
    let width = map.clientWidth;
    new ResizeObserver(() => {
      if (map.clientWidth === width) return;
      width = map.clientWidth;
      setTimeout(() => layout(map));
    }).observe(map);
  });

  document.addEventListener('click', (event) => {
    if (!card.hidden && !card.contains(event.target) && !event.target.closest('.yf-wire')) close(false);
  });
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape') close(true); });
})();

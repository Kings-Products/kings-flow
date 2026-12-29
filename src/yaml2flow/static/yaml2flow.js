/* A graph of cards: lines drawn from the measured cards, zoom, highlight, expand and what a line
   passes on. It only reads the markup the package renders. */
(function () {
  'use strict';
  const SVG = 'http://www.w3.org/2000/svg';
  const CORNER = 6, MARKER_GAP = 2, MARKER_AT = [0.5, 0.35, 0.65, 0.2, 0.8, 0.12, 0.88];
  const state = new WeakMap(); // graph -> { scale, pinned, shown }

  const curve = (x1, y1, x2, y2) => {
    const mid = (x2 - x1) / 2;
    return `M${x1} ${y1} C${x1 + mid} ${y1} ${x2 - mid} ${y2} ${x2} ${y2}`;
  };

  /* leaves to the right, runs along `lane` above or below the cards, enters the target on its left */
  const detour = (from, to, start, end, lane) => {
    const r = CORNER, turn = lane < from.y ? -r : r, back = lane < to.y ? -r : r;
    return `M${from.x} ${from.y} H${start - r} Q${start} ${from.y} ${start} ${from.y + turn} V${lane - turn} `
      + `Q${start} ${lane} ${start + r} ${lane} H${end - r} Q${end} ${lane} ${end} ${lane - back} `
      + `V${to.y + back} Q${end} ${to.y} ${end + r} ${to.y} H${to.x}`;
  };

  const spotOn = (path, size, placed) => {
    const length = path.getTotalLength();
    const spots = MARKER_AT.map((fraction) => {
      const point = path.getPointAtLength(length * fraction);
      const room = Math.min(Infinity, ...placed.map((o) => Math.hypot(point.x - o.x, point.y - o.y) - (size + o.size) / 2));
      return { x: point.x, y: point.y, size, room };
    });
    return spots.find((s) => s.room >= MARKER_GAP) || spots.reduce((best, s) => (s.room > best.room ? s : best));
  };

  const rootOf = (el) => el.closest('[data-yf]');
  const icon = (root, name) => {
    const svg = document.createElementNS(SVG, 'svg');
    svg.setAttribute('class', 'yf-icon');
    svg.setAttribute('aria-hidden', 'true');
    svg.appendChild(document.createElementNS(SVG, 'use')).setAttribute('href', `#${root.dataset.yf}-i-${name}`);
    return svg;
  };
  const edgesOf = (root) => [...root.querySelectorAll('template.yf-edge')];
  const markOf = (graph, from, to) => graph.querySelector(`.yf-mark[data-from="${from}"][data-to="${to}"]`);

  const highlight = (graph, card) => {
    if (rootOf(graph).dataset.highlight === 'off') return;
    const on = card !== null && card !== undefined;
    state.get(graph).shown = card;
    graph.classList.toggle('has-hl', on);
    const touches = (el) => on && (el.dataset.from === card || el.dataset.to === card);
    graph.querySelectorAll('.yf-edges path, .yf-mark').forEach((el) => el.classList.toggle('hl', touches(el)));
    graph.querySelectorAll('.yf-port').forEach((el) => el.classList.toggle('hl', on && el.dataset.card === card));
    graph.querySelectorAll('.yf-card').forEach((el) => el.classList.toggle('is-hl', on && el.dataset.card === card));
  };

  const hint = (figure) => {
    const view = figure.querySelector('.yf-view');
    const over = view.scrollWidth > view.clientWidth + 2;
    figure.classList.toggle('can-right', over && view.scrollLeft + view.clientWidth < view.scrollWidth - 2);
    figure.classList.toggle('can-left', over && view.scrollLeft > 2);
    figure.querySelector('.yf-more').hidden = !over;
  };

  const applyZoom = (graph) => {
    const { scale } = state.get(graph);
    const figure = graph.closest('.yf-figure');
    const wrapper = graph.parentElement;
    const stacked = getComputedStyle(graph).display === 'block';
    graph.style.transform = stacked ? '' : `scale(${scale})`;
    wrapper.style.width = stacked ? '' : `${graph.offsetWidth * scale}px`;
    wrapper.style.height = stacked ? '' : `${graph.offsetHeight * scale}px`;
    const percent = figure.querySelector('.yf-pct');
    if (percent) percent.textContent = `${Math.round(scale * 100)}%`;
    hint(figure);
  };

  const draw = (graph) => {
    const root = rootOf(graph);
    const svg = graph.querySelector('.yf-edges');
    svg.replaceChildren();
    /* the size of the last drawing would otherwise count as content of the graph */
    svg.removeAttribute('width');
    svg.removeAttribute('height');
    /* a redraw must not take the focus from a marker */
    const focused = document.activeElement && document.activeElement.closest('.yf-mark');
    const held = focused && graph.contains(focused) ? focused.dataset : null;
    graph.querySelectorAll('.yf-mark').forEach((mark) => mark.remove());
    graph.style.paddingBottom = '';
    if (getComputedStyle(graph).display === 'block') { applyZoom(graph); return; }
    const data = state.get(graph);
    const column = (number) => Number(graph.querySelector(`.yf-card[data-card="${number}"]`).dataset.col);
    const edges = edgesOf(root).map((template, at) => ({ ...template.dataset, at, a: column(template.dataset.from), b: column(template.dataset.to) }));
    const atTarget = root.dataset.turn === 'target';
    /* edges that skip a column run above the cards; two share a lane when their columns do not
       overlap, unless each is to have its own */
    const own = root.dataset.lanes === 'own';
    const lanes = [];
    edges.filter((e) => e.b - e.a > 1).sort((x, y) => (x.b - x.a) - (y.b - y.a)).forEach((e) => {
      let at = own ? -1 : lanes.findIndex((taken) => taken.every((o) => e.b <= o.a || e.a >= o.b));
      if (at < 0) at = lanes.push([]) - 1;
      lanes[at].push(e);
      e.lane = at;
    });
    const size = (name) => parseFloat(getComputedStyle(graph).getPropertyValue(name)) || 0;
    graph.style.setProperty('--yf-pad', `${12 + lanes.length * size('--yf-lane')}px`);
    const box = graph.getBoundingClientRect();
    const rectOf = (el) => {
      const r = el.getBoundingClientRect();
      return { l: (r.left - box.left) / data.scale, r: (r.right - box.left) / data.scale,
        t: (r.top - box.top) / data.scale, b: (r.bottom - box.top) / data.scale };
    };
    const cards = {};
    graph.querySelectorAll('.yf-card').forEach((card) => {
      const r = rectOf(card);
      cards[card.dataset.card] = { ...r, y: r.t + 20, y2: r.t + 44, col: Number(card.dataset.col) };
    });
    const style = getComputedStyle(graph);
    const top = parseFloat(style.paddingTop) || 0;
    const gap = parseFloat(style.columnGap) || 0;
    const add = (tag, attrs) => {
      const el = document.createElementNS(SVG, tag);
      Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
      svg.appendChild(el);
      return el;
    };
    const ports = [...graph.querySelectorAll('.yf-port')];
    const last = Math.max(...Object.values(cards).map((c) => c.col));
    const skips = (port) => cards[port.dataset.card].col !== (port.dataset.side === 'out' ? last : 0);
    /* the gap, or with `atTarget` the side of a column, where a line goes up or down */
    const leaving = (card) => (atTarget ? `out${card.col}` : card.col);
    const arriving = (card) => (atTarget ? `in${card.col}` : card.col - 1);
    /* how many lines go up or down in each, so that they all fit in it */
    const crowd = {};
    const count = (key) => { crowd[key] = (crowd[key] || 0) + 1; };
    edges.filter((e) => e.lane !== undefined).forEach((e) => { count(leaving(cards[e.from])); count(arriving(cards[e.to])); });
    /* lines of ports go down from their card and those of edges come from above it, so they only
       meet in a gap where an edge reaches below where a port starts: elsewhere they count apart */
    const reach = {}, start = {};
    edges.filter((e) => e.lane !== undefined).forEach((e) => {
      [[leaving(cards[e.from]), cards[e.from].y], [arriving(cards[e.to]), cards[e.to].y]].forEach(([key, y]) => {
        reach[key] = Math.max(y, reach[key] || 0);
      });
    });
    ports.filter(skips).forEach((port) => {
      const card = cards[port.dataset.card];
      const key = port.dataset.side === 'out' ? leaving(card) : arriving(card);
      start[key] = Math.min(card.y2, start[key] ?? Infinity);
    });
    const meet = (key) => atTarget || !(key in reach) || reach[key] > start[key];
    const apart = (key, out) => `${out ? 'out' : 'in'}-port${key}`;
    /* what enters is counted from the right of a gap and the rest from the left, so one more
       place keeps the two from meeting */
    const fromLeft = new Set(Object.keys(crowd));
    const entering = new Set();
    ports.filter(skips).forEach((port) => {
      const card = cards[port.dataset.card];
      const out = port.dataset.side === 'out';
      const key = out ? leaving(card) : arriving(card);
      count(meet(key) ? key : apart(key, out));
      (out ? fromLeft : entering).add(String(key));
    });
    if (!atTarget) entering.forEach((key) => { if (fromLeft.has(key) && meet(key)) count(key); });
    const used = {};
    /* the offset, from its side of a gap, of its next line */
    const slot = (key, side = key) => {
      used[side] = (used[side] || 0) + 1;
      return 6 + used[side] * Math.min(8, (gap - 12) / crowd[key]);
    };
    const placed = [];
    edges.forEach((edge) => {
      const from = cards[edge.from], to = cards[edge.to];
      let d;
      if (edge.lane === undefined) d = curve(from.r, from.y, to.l, to.y);
      else {
        const lane = top - size('--yf-lane-first') - edge.lane * size('--yf-lane');
        const first = from.r + slot(leaving(from));
        const second = atTarget ? to.l - slot(arriving(to)) : to.l - gap + slot(arriving(to));
        d = detour({ x: from.r, y: from.y }, { x: to.l, y: to.y }, first, second, lane);
      }
      const path = add('path', { d, class: `yf-${edge.line}${edge.uncertain !== undefined && !edge.icon ? ' yf-is-uncertain' : ''}`, 'data-from': edge.from, 'data-to': edge.to });
      add('circle', { cx: from.r, cy: from.y, r: 3 });
      add('circle', { cx: to.l, cy: to.y, r: 3 });
      if (!edge.icon) return;
      const large = edge.large !== undefined;
      const spot = spotOn(path, size(large ? '--yf-marker-large' : '--yf-marker'), placed);
      placed.push(spot);
      const mark = document.createElement('button');
      mark.type = 'button';
      mark.className = `yf-mark${large ? ' yf-large' : ''}${edge.uncertain !== undefined ? ' yf-is-uncertain' : ''}`;
      mark.appendChild(icon(root, edge.icon));
      mark.style.left = `${spot.x}px`;
      mark.style.top = `${spot.y}px`;
      mark.dataset.from = edge.from;
      mark.dataset.to = edge.to;
      mark.dataset.edge = edge.at;
      mark.setAttribute('aria-haspopup', 'dialog');
      mark.setAttribute('aria-expanded', 'false');
      mark.setAttribute('aria-label', edge.label);
      graph.appendChild(mark);
    });

    /* ports: a curve from the first or last column, else a lane below the cards */
    const lowest = Math.max(0, ...[...graph.querySelectorAll('.yf-card, .yf-port')].map((el) => rectOf(el).b));
    const bottom = lowest + size('--yf-port-lane');
    let below = 0;
    const away = Math.min(6, (gap - 12) / ports.filter(skips).length);
    ports.forEach((port) => {
      const card = cards[port.dataset.card];
      const at = rectOf(port);
      const y = at.t + 22;
      const out = port.dataset.side === 'out';
      let d;
      if (out && card.col === last) d = curve(card.r, card.y2, at.l, y);
      else if (!out && card.col === 0) d = curve(at.r, y, card.l, card.y2);
      else {
        const lane = bottom + below * size('--yf-port-lane');
        below += 1;
        const start = out ? { x: card.r, y: card.y2 } : { x: at.r, y };
        const end = out ? { x: at.l, y } : { x: card.l, y: card.y2 };
        /* what enters has its own count: its place is measured from the right */
        const key = out ? leaving(card) : arriving(card);
        const counted = meet(key) ? key : apart(key, out);
        const beside = slot(counted, atTarget || out ? counted : `enter${counted}`);
        const first = out ? card.r + beside : at.r + 10 + below * away;
        const second = out ? at.l - 10 - below * away : card.l - beside;
        d = detour(start, end, first, second, lane);
      }
      add('path', { d, class: 'yf-port-line', 'data-from': out ? port.dataset.card : 'port', 'data-to': out ? 'port' : port.dataset.card });
    });
    /* not the scroll height: the lines, not sized yet, are 150 high and would hide a missing
       lane in a short graph */
    const height = graph.offsetHeight;
    const needed = below ? bottom + below * size('--yf-port-lane') + 8 : height;
    if (needed > height) graph.style.paddingBottom = `${(parseFloat(style.paddingBottom) || 0) + needed - height}px`;
    svg.setAttribute('width', graph.scrollWidth);
    svg.setAttribute('height', graph.scrollHeight);
    applyZoom(graph);
    highlight(graph, data.shown);
    if (held) markOf(graph, held.from, held.to)?.focus({ preventScroll: true });
    /* an open popover now belongs to the new marker of the same edge */
    if (trigger && !trigger.isConnected && owner.contains(graph)) {
      const again = markOf(graph, trigger.dataset.from, trigger.dataset.to);
      if (again) { trigger = again; again.setAttribute('aria-expanded', 'true'); }
    }
  };

  const setScale = (graph, scale) => {
    state.get(graph).scale = Math.max(0.4, Math.min(1.6, Math.round(scale * 100) / 100));
    close(false);
    applyZoom(graph);
  };

  const zoom = (control) => {
    const figure = control.closest('.yf-figure');
    const graph = figure.querySelector('.yf-graph');
    const { scale } = state.get(graph);
    if (control.dataset.yfZoom === 'in') return setScale(graph, scale + 0.1);
    if (control.dataset.yfZoom === 'out') return setScale(graph, scale - 0.1);
    const view = figure.querySelector('.yf-view');
    const style = getComputedStyle(view);
    const room = view.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    return setScale(graph, Math.min(1, room / graph.offsetWidth));
  };

  let trigger = null;
  let owner = null; // the figure of the open popover
  let openedAt = 0; // where the graph was scrolled to when the popover opened
  function close(focus) {
    document.querySelectorAll('.yf-pop').forEach((pop) => { pop.hidden = true; pop.replaceChildren(); });
    if (trigger) {
      trigger.setAttribute('aria-expanded', 'false');
      if (focus) trigger.focus({ preventScroll: true });
    }
    trigger = null;
  }

  /* the content is rendered with the page, and only copied here */
  const open = (control) => {
    const root = rootOf(control);
    const figure = control.closest('.yf-figure');
    const pop = figure.querySelector('.yf-pop');
    const template = control.dataset.port === undefined
      ? edgesOf(root)[control.dataset.edge]
      : root.querySelector(`template.yf-port-data[data-port="${control.dataset.port}"]`);
    close(false);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'yf-btn yf-close';
    button.setAttribute('aria-label', 'Close');
    button.appendChild(icon(root, 'close'));
    button.addEventListener('click', () => close(true));
    pop.append(button, template.content.cloneNode(true));
    const heading = pop.querySelector('h3');
    heading.id = `${pop.id}-title`;
    pop.setAttribute('aria-labelledby', heading.id);
    pop.hidden = false;
    const frame = figure.getBoundingClientRect();
    const at = control.getBoundingClientRect();
    const left = at.left - frame.left + at.width / 2 - pop.offsetWidth / 2;
    pop.style.left = `${Math.max(8, Math.min(left, frame.width - pop.offsetWidth - 8))}px`;
    let top = at.bottom - frame.top + 8;
    if (root.dataset.flip !== undefined && top + pop.offsetHeight > frame.height + 200) {
      top = at.top - frame.top - pop.offsetHeight - 8;
    }
    pop.style.top = `${top}px`;
    trigger = control;
    owner = figure;
    openedAt = figure.querySelector('.yf-view').scrollLeft;
    control.setAttribute('aria-expanded', 'true');
    button.focus();
  };

  const setOpen = (head, on) => {
    head.setAttribute('aria-expanded', String(on));
    head.closest('.yf-card').classList.toggle('is-open', on);
    head.closest('.yf-card').querySelector('.yf-steps').hidden = !on;
  };

  document.querySelectorAll('[data-yf]').forEach((root) => {
    if (root.classList.contains('is-drawn')) return;
    const graph = root.querySelector('.yf-graph');
    state.set(graph, { scale: 1, pinned: null, shown: null });
    const heads = [...graph.querySelectorAll('button.yf-head')];
    const all = root.querySelector('[data-yf-all]');
    const sync = () => {
      if (all) all.textContent = heads.every((h) => h.getAttribute('aria-expanded') === 'true') ? 'Collapse all' : 'Expand all';
    };
    if (all) all.hidden = false;
    graph.querySelectorAll('.yf-card[data-closed] button.yf-head').forEach((head) => setOpen(head, false));
    sync();
    /* shown by the markup, so that they can be read without the script */
    graph.querySelectorAll('button.yf-expand').forEach((tag) => {
      document.getElementById(tag.getAttribute('aria-controls')).hidden = true;
    });
    /* from here on the lines say what the cards otherwise say in words */
    root.classList.add('is-drawn');
    root.querySelectorAll('.yf-zoom-tools, .yf-legend .yf-drawn').forEach((el) => { el.hidden = false; });
    root.addEventListener('click', (event) => {
      const head = event.target.closest('.yf-head');
      const control = event.target.closest('[data-yf-zoom]');
      const mark = event.target.closest('button.yf-mark, button.yf-port');
      const expand = event.target.closest('button.yf-expand');
      if (control) zoom(control);
      else if (mark) { if (trigger === mark) close(true); else open(mark); }
      else if (expand) {
        const on = expand.getAttribute('aria-expanded') !== 'true';
        expand.setAttribute('aria-expanded', String(on));
        document.getElementById(expand.getAttribute('aria-controls')).hidden = !on;
      } else if (all && event.target.closest('[data-yf-all]')) {
        const on = all.textContent === 'Expand all';
        heads.forEach((h) => setOpen(h, on));
        sync();
      } else if (head) {
        if (head.hasAttribute('aria-controls')) setOpen(head, head.getAttribute('aria-expanded') !== 'true');
        const card = head.closest('.yf-card').dataset.card;
        const data = state.get(graph);
        data.pinned = data.pinned === card ? null : card;
        highlight(graph, data.pinned);
        sync();
      }
    });
    graph.addEventListener('mouseover', (e) => { const card = e.target.closest('.yf-card'); if (card) highlight(graph, card.dataset.card); });
    graph.addEventListener('mouseleave', () => highlight(graph, state.get(graph).pinned));
    graph.addEventListener('focusin', (e) => { const card = e.target.closest('.yf-card'); if (card) highlight(graph, card.dataset.card); });
    graph.addEventListener('focusout', (e) => {
      if (!graph.contains(e.relatedTarget)) highlight(graph, state.get(graph).pinned);
    });
    const view = root.querySelector('.yf-view');
    view.addEventListener('scroll', () => {
      hint(graph.closest('.yf-figure'));
      if (trigger && graph.contains(trigger) && view.scrollLeft !== openedAt) {
        close(root.querySelector('.yf-pop').contains(document.activeElement));
      }
    }, { passive: true });
    draw(graph);
    const observer = new ResizeObserver(() => draw(graph));
    observer.observe(graph);
    observer.observe(view);
    document.fonts.ready.then(() => draw(graph));
  });

  /* one column of cards has no lines: paper that keeps the drawing needs them drawn before */
  const kept = [...document.querySelectorAll('.yf[data-print]')]
    .filter((root) => state.has(root.querySelector('.yf-graph')));
  const redraw = (root) => root.querySelectorAll('.yf-graph').forEach((graph) => { if (state.has(graph)) draw(graph); });
  let restore = [];
  window.addEventListener('beforeprint', () => {
    if (restore.length) return;
    restore = kept.map((root) => {
      const { stack } = root.dataset;
      const { containerType, contain } = root.style;
      delete root.dataset.stack;
      root.style.containerType = 'normal';
      root.style.contain = 'inline-size';
      redraw(root);
      return () => {
        if (stack !== undefined) root.dataset.stack = stack;
        root.style.containerType = containerType;
        root.style.contain = contain;
        redraw(root);
      };
    });
  });
  window.addEventListener('afterprint', () => {
    restore.forEach((undo) => undo());
    restore = [];
  });

  document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && trigger) close(true); });
  document.addEventListener('click', (event) => {
    if (trigger && !event.target.closest('.yf-pop, button.yf-mark, button.yf-port')) close(false);
  });
})();

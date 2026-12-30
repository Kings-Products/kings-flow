"""The script of a map in headless Chrome."""

import unittest

from chrome import find_chrome, needs_chrome, run_page
from support import FolderCase
from yaml2flow import (
    Map,
    MapColumn,
    MapItem,
    MapLink,
    MapPlace,
    Part,
    Strength,
    page,
    render_map,
    stylesheet,
)
from yaml2flow import script as map_script

CHROME = find_chrome()

LOOK = """
const map = document.querySelector('.yf-map');
const nodes = [...map.querySelectorAll('.yf-node')];
const wires = [...map.querySelectorAll('.yf-wire')];
const tops = () => nodes.map((n) => parseFloat(n.style.top));
const paths = () => wires.map((w) => w.querySelector('.yf-ink').getAttribute('d'));
const shown = (e) => getComputedStyle(e).display !== 'none';
"""

BEHAVIOUR = (
    LOOK
    + """
out.drawn = [map.classList.contains('is-drawn'), shown(document.querySelector('.yf-map-list'))];
out.weak = shown(wires[0]);
nodes[0].dispatchEvent(new PointerEvent('pointerover', { bubbles: true }));
out.hover = [shown(wires[0]), wires[1].classList.contains('yf-on'), nodes[1].classList.contains('yf-dim')];
map.dispatchEvent(new PointerEvent('pointerleave'));
const before = [tops(), paths()];
const fold = map.querySelector('details');
fold.open = true;
await wait(100);
out.opened = [fold.closest('.yf-node').offsetHeight > 70, String(tops()) !== String(before[0])];
fold.open = false;
await wait(100);
out.closed = String([tops(), paths()]) === String(before);
nodes[2].hidden = true;
map.classList.add('yf-weak-shown');
map.dispatchEvent(new CustomEvent('yf:layout'));
out.host = [shown(wires[0]), wires.map((w) => w.hasAttribute('hidden')), String(tops()) !== String(before[0])];
nodes[2].hidden = false;
map.dispatchEvent(new CustomEvent('yf:layout'));
const strong = wires[1];
out.role = [strong.getAttribute('role'), strong.getAttribute('tabindex')];
strong.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
const card = document.querySelector('.yf-map-card');
out.dialog = [card.hidden, map.contains(card), card.querySelector('.yf-said').textContent.trim()];
document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
out.escaped = [card.hidden, document.activeElement === strong];
strong.dispatchEvent(new MouseEvent('click', { bubbles: true }));
map.dispatchEvent(new CustomEvent('yf:close'));
out.asked = card.hidden;
const link = wires[2];
const modified = new MouseEvent('click', { bubbles: true, cancelable: true, metaKey: true });
link.addEventListener('click', (e) => setTimeout(() => e.preventDefault()));
let prevented;
map.addEventListener('click', (e) => { prevented = e.defaultPrevented; e.preventDefault(); }, { once: true });
link.dispatchEvent(modified);
out.modified = [prevented, card.hidden];
link.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
out.plain = [card.hidden, card.querySelector('.yf-said').textContent.trim()];
document.body.click();
out.outside = card.hidden;
"""
)

NARROW = (
    LOOK
    + """
out.width = map.querySelector('.yf-map-draw').clientWidth;
out.inside = paths().every((d) => d.match(/-?[\\d.]+/g).every((n) => +n > -10));
out.moved = wires.map((w) => w.querySelector('.yf-ink').getAttribute('d').split(' ')[0] !== 'M' + w.dataset.x.split(' ')[0]);
"""
)

FOCUS = (
    LOOK
    + """
const hot = () => nodes.map((n) => n.classList.contains('yf-hot'));
const faded = () => wires.map((w) => w.classList.contains('yf-off'));
nodes[1].dispatchEvent(new PointerEvent('pointerover', { bubbles: true, pointerType: 'touch' }));
out.touch = hot();
/* a headless window without the focus sends no focus events of its own */
const send = (type) => nodes[1].dispatchEvent(new FocusEvent(type, { bubbles: true }));
nodes[1].focus();
send('focusin');
out.focus = [document.activeElement === nodes[1], hot(), faded()];
nodes[1].blur();
send('focusout');
out.blur = hot();
nodes[1].click();
map.dispatchEvent(new PointerEvent('pointerleave'));
nodes[1].blur();
nodes[1].click();
out.tap = [document.activeElement === nodes[1], hot()];
/* a box that already has the focus gets no new focus event from the next tap */
map.dispatchEvent(new PointerEvent('pointerleave'));
nodes[1].click();
out.again = hot();
const toggle = map.querySelector('[data-yf-weak]');
const state = () => [toggle.getAttribute('aria-pressed'), shown(wires[0])];
nodes[1].blur();
out.toggle = [[!toggle.hidden, ...state()]];
toggle.click();
out.toggle.push(state());
toggle.click();
out.toggle.push(state());
map.classList.add('yf-weak-shown');
map.dispatchEvent(new CustomEvent('yf:layout'));
out.toggle.push(state());
"""
)

DIALOG = (
    LOOK
    + """
const card = () => document.querySelector('.yf-map-card');
const press = (wire, key) => wire.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
press(wires[1], ' ');
out.space = [card().hidden, card().getAttribute('role'), card().getAttribute('aria-label'), document.activeElement === card().querySelector('button')];
const elsewhere = map.querySelector('summary');
elsewhere.focus();
document.body.click();
out.outside = [card().hidden, document.activeElement === elsewhere];
press(wires[2], ' ');
out.link = card().hidden;
card().querySelector('button').click();
out.back = document.activeElement === wires[2];
"""
)

CROSSING = (
    LOOK
    + """
const ink = wires[0].querySelector('.yf-ink');
const at = ink.getPointAtLength(ink.getTotalLength() / 2).matrixTransform(ink.getScreenCTM());
document.elementFromPoint(at.x, at.y).dispatchEvent(new MouseEvent('click', { bubbles: true, clientX: at.x, clientY: at.y, detail: 1 }));
const card = document.querySelector('.yf-map-card');
out.count = card.querySelector('.yf-map-count')?.textContent;
out.said = [...card.querySelectorAll('.yf-said')].map((e) => e.textContent.trim()).sort();
"""
)

SAID = """
document.querySelector('.yf-wire').dispatchEvent(new MouseEvent('click', { bubbles: true }));
out.said = document.querySelector('.yf-map-card .yf-said, .yf-map-card .mine').textContent.trim();
"""

# A box taller than counted, its fold opened and closed with the focus on it.
FOLDED = """
const node = document.querySelector('.yf-node');
const fold = node.querySelector('details');
const size = () => [node.offsetHeight, node.scrollHeight - node.clientHeight <= 1];
out.before = size();
fold.querySelector('summary').focus();
out.focused = node.matches(':focus-within');
fold.open = true;
await wait(100);
fold.open = false;
await wait(100);
out.after = size();
"""

SHARED = (
    LOOK
    + """
const state = () => wires.map((w) => [w.classList.contains('yf-on'), w.classList.contains('yf-off')]);
const card = () => document.querySelector('.yf-map-card');
out.clicks = wires.slice(0, 2).map((wire) => {
  wire.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  const seen = [state(), [...card().querySelectorAll('.mine')].length, !!card().querySelector('.yf-map-count')];
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
  return seen;
});
"""
)

RETAP = (
    LOOK
    + """
const hot = () => nodes[1].classList.contains('yf-hot');
const card = () => document.querySelector('.yf-map-card');
wires[2].dispatchEvent(new MouseEvent('click', { bubbles: true }));
nodes[1].click();
out.closed = [card().hidden, hot()];
map.dispatchEvent(new PointerEvent('pointerleave'));
out.left = hot();
nodes[1].click();
out.again = hot();
"""
)

THEMED = """
const map = getComputedStyle(document.querySelector('.yf-map'));
const button = getComputedStyle(document.querySelector('[data-yf-weak]'));
out.color = [button.color, map.color, getComputedStyle(document.body).color];
out.font = [button.fontFamily, map.fontFamily];
"""

# The page as the server placed it is kept, to compare with what the script places.
SNAPSHOT = """<script>window.placed = () => [...document.querySelectorAll('.yf-node')].map((n) => parseFloat(n.style.top))
  .concat([...document.querySelectorAll('.yf-ink, .yf-tip')].flatMap((p) => p.getAttribute('d').match(/-?[\\d.]+/g).map(Number)));
window.before = placed();</script>"""

SAME = """
const after = placed();
out.count = [before.length, after.length];
out.moved = Math.max(...after.map((x, i) => Math.abs(x - before[i])));
"""

# A headless browser may draw no frame after a change of size, so the test calls the observers.
OBSERVERS = (
    "window.observers = []; window.ResizeObserver = class {"
    " constructor(call) { observers.push(call); } observe() {} };"
)

RESIZED = (
    LOOK
    + """
const resize = async (width) => {
  map.style.width = width;
  observers.forEach((call) => call([]));
  await wait(50);
};
const before = paths();
await resize('800px');
out.redrawn = paths().every((d, i) => d !== before[i]);
await resize('');
out.after = paths();
out.before = before;
"""
)

BULGE = r"""
const xs = [...document.querySelectorAll('.yf-ink')].flatMap((p) => p.getAttribute('d').match(/-?[\d.]+/g).map(Number).filter((_, i) => i % 2 === 0));
out.left = Math.min(...xs);
"""

GROWN = """
const nodes = [...document.querySelectorAll('.yf-node')];
out.over = nodes.map((n) => n.scrollHeight - n.clientHeight <= 1);
out.grew = nodes.map((n) => n.style.height === 'auto');
const [a, b] = nodes.map((n) => n.getBoundingClientRect());
out.apart = b.top - a.bottom >= 7;
"""

TITLES = """
const columns = [...document.querySelectorAll('.yf-mcol')];
const top = Math.min(...[...document.querySelectorAll('.yf-node')].map((n) => n.getBoundingClientRect().top));
out.titles = columns.map((column) => {
  const title = column.querySelector('.yf-mcol-title');
  const span = title.querySelector('span');
  const words = document.createRange();
  words.selectNodeContents(span);
  const r = span.getBoundingClientRect();
  return {
    inside: r.right <= column.getBoundingClientRect().right + 1 && r.bottom <= top + 1,
    cut: span.scrollWidth > span.clientWidth,
    ellipsis: getComputedStyle(span).textOverflow === 'ellipsis',
    lines: Math.round(span.clientHeight / 21),
    gap: title.getBoundingClientRect().top + 37 - words.getBoundingClientRect().bottom,
    full: title.title.length,
  };
});
"""

SCROLLS = """
const scroll = document.querySelector('.yf-map-scroll');
out.width = document.querySelector('.yf-map-draw').clientWidth;
out.scrolls = scroll.scrollWidth > scroll.clientWidth;
"""

LISTED = """
out.shown = ['.yf-map', '.yf-map-list'].map((s) => getComputedStyle(document.querySelector(s)).display !== 'none');
"""

HIDDEN = """
out.draw = getComputedStyle(document.querySelector('.yf-map-draw')).display;
"""


def shop() -> Map:
    files = (Part("a.md", code=True), Part("b.md", code=True))
    return Map(
        columns=(
            MapColumn("apps", "Apps", (MapItem("web", "Web", files=files), MapItem("app", "App"))),
            MapColumn("services", "Services", (MapItem("pay", "Pay"), MapItem("log", "Log"))),
        ),
        links=(
            MapLink("web", "log", Strength.WEAK),
            MapLink("web", "pay"),
            MapLink("app", "log", href="#log"),
        ),
    )


def pair(*links: MapLink) -> Map:
    """Two boxes on each side, each with a link to focus."""
    columns = (
        MapColumn("a", "A", (MapItem("x", "X", href="#x"), MapItem("y", "Y"))),
        MapColumn("b", "B", (MapItem("p", "P"), MapItem("q", "Q"))),
    )
    return Map(columns, links)


def column_of(count: int, place: MapPlace | None = None) -> Map:
    items = tuple(MapItem(f"i{n}", f"item {n}") for n in range(count))
    return Map(
        (
            MapColumn("a", "A", items, place=place),
            MapColumn("b", "B", (MapItem("z", "Z"),), place=MapPlace(738, 260, 446, 260)),
        ),
        (MapLink("i0", f"i{count - 1}"),),
    )


@needs_chrome
class MapScriptTest(FolderCase):
    def run_html(self, html: str, script: str, width: int = 1400) -> dict:
        path = self.folder / "map.html"
        path.write_text(html, encoding="utf-8")
        out = run_page(CHROME, path, script, width=width)
        self.assertNotIn("error", out)
        return out

    def run_map(self, script: str, width: int = 1400, drawn: Map | None = None, **options) -> dict:
        return self.run_html(page(drawn or shop(), **options), script, width)

    def embedded(
        self, room: int, script: str, scripted: bool = True, drawn: Map | None = None
    ) -> dict:
        """The drawing and list of a map in a column `room` pixels wide of a wide window, with no
        style but the sheet of the library."""
        rendered = render_map(drawn or shop())
        code = f"<script>{map_script()}</script>" if scripted else ""
        html = (
            f"<!doctype html><html><head><style>{stylesheet()}</style></head><body>"
            f'<div style="width:{room}px">{rendered.drawing}{rendered.listing}</div>{code}</body></html>'
        )
        return self.run_html(html, script)

    def test_the_drawing_answers_the_reader_and_the_page(self):
        out = self.run_map(BEHAVIOUR)

        self.assertEqual(out["drawn"], [True, False])
        self.assertEqual((out["weak"], out["hover"]), (False, [True, True, True]))
        self.assertEqual((out["opened"], out["closed"]), ([True, True], True))
        self.assertEqual(out["host"], [True, [False, True, False], True])
        self.assertEqual(out["role"], ["button", "0"])
        self.assertEqual(out["dialog"], [False, True, "Web calls Pay"])
        self.assertEqual((out["escaped"], out["asked"]), ([True, True], True))
        self.assertEqual(out["modified"], [False, True])
        self.assertEqual(out["plain"], [False, "App calls Log"])
        self.assertTrue(out["outside"])

    def test_focus_and_tap_show_the_lines_of_a_box(self):
        out = self.run_map(FOCUS)

        only_app = [False, True, False, False]
        self.assertEqual(out["touch"], [False] * 4)
        self.assertEqual(out["focus"], [True, only_app, [True, True, False]])
        self.assertEqual((out["blur"], out["tap"]), ([False] * 4, [True, only_app]))
        self.assertEqual(out["again"], only_app)
        self.assertEqual(
            out["toggle"],
            [[True, "false", False], ["true", True], ["false", False], ["true", True]],
        )

    def test_the_dialog_takes_the_focus_and_gives_it_back(self):
        out = self.run_map(DIALOG)

        self.assertEqual(out["space"], [False, "dialog", "Details", True])
        self.assertEqual(out["outside"], [True, True])
        self.assertEqual((out["link"], out["back"]), (False, True))

    def test_a_click_opens_every_line_under_the_pointer(self):
        out = self.run_map(CROSSING, drawn=pair(MapLink("x", "q"), MapLink("y", "p")))

        self.assertEqual(out["count"], "2 lines here")
        self.assertEqual(out["said"], ["X calls Q", "Y calls P"])

    def test_crossing_lines_that_open_the_same_element_say_it_once(self):
        drawn = pair(MapLink("x", "q", ident="theirs"), MapLink("y", "p", ident="theirs"))
        html = page(drawn).replace("</main>", '<p id="theirs" class="yf-said">theirs</p></main>')

        out = self.run_html(html, CROSSING)

        self.assertEqual((out.get("count"), out["said"]), (None, ["theirs"]))

    def test_the_element_of_the_page_is_opened_only_when_it_exists(self):
        drawn = pair(MapLink("x", "p", ident="theirs", said=((Part("why"),),)))
        for held, said in (("", "why"), ('<p id="theirs" class="mine">theirs</p>', "theirs")):
            with self.subTest(said):
                html = page(drawn).replace("</main>", f"{held}</main>")

                out = self.run_html(html, SAID)

                self.assertEqual(out["said"], said)

    def test_the_script_places_everything_where_the_page_had_it(self):
        links = (*(MapLink(f"i{n}", "z") for n in range(3)), MapLink("i0", "i2"))
        items = tuple(MapItem(f"i{n}", f"item {n}") for n in range(4))
        columns = (MapColumn("a", "A", items), MapColumn("b", "B", (MapItem("z", "Z"),)))
        html = page(Map(columns, links)).replace("<script>", f"{SNAPSHOT}<script>", 1)

        out = self.run_html(html, SAME)

        self.assertEqual(out["count"][0], out["count"][1])
        self.assertLess(out["moved"], 0.1)

    def test_the_drawing_is_placed_again_when_its_room_changes(self):
        html = page(shop()).replace("<body>", f"<body><script>{OBSERVERS}</script>")

        out = self.run_html(html, RESIZED)

        self.assertEqual((out["redrawn"], out["after"]), (True, out["before"]))

    def test_in_a_narrow_room_the_lines_follow_the_columns(self):
        out = self.run_map(NARROW, width=800, list_at=0)

        self.assertLess(out["width"], 900)
        self.assertEqual((out["inside"], out["moved"]), (True, [True, True, True]))

    def test_in_a_narrow_room_a_line_inside_a_column_stays_in_the_drawing(self):
        # a column at the edge, with a line that would leave it by more than the edge allows
        place = MapPlace(72, 260, 0, 260, bulge=-70)

        out = self.run_map(BULGE, width=800, list_at=0, drawn=column_of(20, place))

        # the end of a line stops short of its box, so a control point may pass the edge by that much
        self.assertGreaterEqual(out["left"], -3)

    def test_a_box_grows_when_its_title_takes_more_lines_than_counted(self):
        # a place that counts far more letters in a line than fit
        place = MapPlace(72, 260, 24, 260, chars=100)
        items = (MapItem("a", "M" * 60), MapItem("b", "short"))

        out = self.run_map(GROWN, drawn=Map((MapColumn("c", "C", items, place=place),)))

        self.assertEqual(
            (out["over"], out["grew"], out["apart"]), ([True, True], [True, False], True)
        )

    def test_a_box_that_shows_what_passes_its_edge_keeps_its_height(self):
        place = MapPlace(72, 260, 24, 260, chars=100)
        drawn = Map(
            (MapColumn("c", "C", (MapItem("a", "M" * 60), MapItem("b", "b")), place=place),)
        )
        look = "<style>.yf-map .yf-node { overflow: visible; }</style></head>"

        out = self.run_html(page(drawn).replace("</head>", look), GROWN)

        self.assertEqual((out["over"], out["grew"]), ([False, True], [False, False]))

    def test_a_long_column_title_stays_in_its_column_and_above_the_boxes(self):
        long = "Everything behind the public gateway of the shop and then some more of it"
        columns = (
            MapColumn("a", long, (MapItem("x", "X"),)),
            MapColumn("b", "W" * 90, (MapItem("y", "Y"),), href="#b"),
            MapColumn("c", "Short", (MapItem("z", "Z"),)),
        )

        out = self.embedded(1200, TITLES, drawn=Map(columns))

        plain, linked, short = out["titles"]

        self.assertEqual([t["inside"] for t in (plain, linked, short)], [True] * 3)
        self.assertEqual((plain["cut"], plain["ellipsis"], plain["lines"]), (True, True, 1))
        self.assertEqual((linked["cut"], linked["lines"]), (False, 2))
        self.assertLess(short["gap"], 6)
        self.assertEqual((plain["full"], linked["full"]), (len(long), 90))

    def test_a_focused_box_keeps_its_room_when_its_fold_closes(self):
        place = MapPlace(72, 260, 24, 260, chars=100)
        files = (Part("a.md", code=True),)
        items = (MapItem("a", "M" * 60, files=files), MapItem("b", "b"))

        out = self.run_map(FOLDED, drawn=Map((MapColumn("c", "C", items, place=place),)))

        self.assertTrue(out["focused"])
        self.assertTrue(out["before"][1])
        self.assertEqual(out["after"], out["before"])

    def test_lines_that_open_the_same_element_are_marked_together_and_said_once(self):
        drawn = pair(
            MapLink("x", "p", ident="theirs"),
            MapLink("p", "y", ident="theirs"),
            MapLink("y", "q"),
        )
        html = page(drawn).replace("</main>", '<p id="theirs" class="mine">theirs</p></main>')

        out = self.run_html(html, SHARED)

        marked = [[True, False], [True, False], [False, True]]
        self.assertEqual(out["clicks"], [[marked, 1, False]] * 2)

    def test_a_box_tapped_while_a_line_is_open_answers_taps_after_it(self):
        out = self.run_map(RETAP)

        self.assertEqual((out["closed"], out["left"], out["again"]), ([True, True], False, True))

    def test_the_button_of_the_legend_takes_the_colour_and_font_around_the_drawing(self):
        rendered = render_map(shop())
        html = (
            f"<!doctype html><html><head><style>{stylesheet()}</style></head>"
            '<body style="color:#000;background:#fff"><div data-theme="dark">'
            f"{rendered.drawing}</div><script>{map_script()}</script></body></html>"
        )

        out = self.run_html(html, THEMED)

        self.assertEqual(out["color"][0], out["color"][1])
        self.assertNotEqual(out["color"][0], out["color"][2])
        self.assertEqual(out["font"][0], out["font"][1])

    def test_a_narrow_column_of_a_wide_window_scrolls_the_drawing(self):
        out = self.embedded(400, SCROLLS)

        self.assertEqual((out["width"], out["scrolls"]), (660, True))

    def test_without_the_script_a_narrow_column_leaves_the_drawing_to_the_list(self):
        for room, draw in ((600, "none"), (1000, "block")):
            with self.subTest(room):
                out = self.embedded(room, HIDDEN, scripted=False)

                self.assertEqual(out["draw"], draw)

    def test_a_narrow_window_shows_the_list_in_place_of_the_drawing(self):
        for width, shown in ((1400, [True, False]), (900, [False, True])):
            with self.subTest(width):
                out = self.run_map(LISTED, width=width)

                self.assertEqual(out["shown"], shown)


if __name__ == "__main__":
    unittest.main()

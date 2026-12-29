"""The built-in icons: the content of SVG symbols drawn in a `0 0 24 24` view box."""

ICONS = {
    "minus": '<path d="M6 12h12"/>',
    "plus": '<path d="M6 12h12M12 6v12"/>',
    "fit": '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>',
    "chevron": '<path d="m9 6 6 6-6 6"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "value": '<path d="M12 6.5 17.5 12 12 17.5 6.5 12z"/>',
    "note": '<path d="M5 4.5h14V15l-4.5 4.5H5z"/><path d="M14.5 19.5V15H19"/>',
    "file": '<path d="M7 3.5h6.5L18 8v12.5H7z"/><path d="M13.5 3.5V8H18"/>',
    "box": '<path d="M4 7.5h16v3H4z"/><path d="M5.5 10.5v9h13v-9"/><path d="M10 13.5h4"/>',
    "tag": '<path d="M3.5 12.5V4h8.5l8.5 8.5-8 8z"/><circle cx="8" cy="8.5" r="1.2"/>',
    "globe": (
        '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17"/>'
        '<path d="M12 3.5c2.4 2.4 3.5 5.2 3.5 8.5s-1.1 6.1-3.5 8.5c-2.4-2.4-3.5-5.2-3.5-8.5'
        's1.1-6.1 3.5-8.5z"/>'
    ),
}

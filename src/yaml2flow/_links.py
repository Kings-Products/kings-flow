"""Which addresses may become links."""

from urllib.parse import urlsplit


def safe_href(address: str | None) -> str | None:
    """The address when it is `http(s)`, relative or a fragment; None for any other.

    Args:
        address: Text that may come from anyone.
    """
    if not address or any(char <= " " or char in "\\\x7f" for char in address):
        return None
    if address.startswith("//"):
        return None
    try:
        parts = urlsplit(address)
    except ValueError:
        return None
    if parts.scheme:
        return address if parts.scheme in ("http", "https") and parts.netloc else None
    return address

"""Which addresses may become links."""

from urllib.parse import urlsplit


class TrustedLink(str):
    """An address its author built and vouches for, such as one under a base the operator set.

    It becomes a link without the check of `safe_href`, so it may be `file:`, `data:`,
    protocol-relative or hold a space; it is still escaped, and a `javascript:` address is still
    refused. Never make one from text somebody else wrote.
    """


def safe_href(address: str | None) -> str | None:
    """The address when it may become a link: `http(s)`, relative, a fragment or a `TrustedLink`.

    Returns None for any other.

    Args:
        address: Text that may come from anyone.
    """
    if isinstance(address, TrustedLink):
        # A browser drops spaces and control characters before it reads the scheme.
        bare = "".join(char for char in address if char > " ").lower()
        return None if not bare or bare.startswith("javascript:") else address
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

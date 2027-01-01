"""RFC 6902 patch & unified diff utilities."""

from .rfc6902 import (
    apply_rfc6902_patch,
    escape_pointer,
    generate_rfc6902_patch,
    unescape_pointer,
    unified_diff,
)

__all__ = ["apply_rfc6902_patch", "escape_pointer", "generate_rfc6902_patch", "unescape_pointer", "unified_diff"]

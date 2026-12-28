"""Check portable exports before any destination file is written."""
import re

# Consume web links as one token, including balanced-looking path punctuation.
_WEB = re.compile(r"""https?://[^\s<>"'`\\]+""", re.I)
_LOCAL = re.compile(
    r"""(?i:file:)(?://[^/\s\\]*)?/+(?:[a-zA-Z]:[\\/]|(?:home|Users|root)/)"""
    r"""|(?<![\w./\\~-])(?:[A-Za-z]:[\\/]|/(?:home|Users|root)/)"""
    r"""|\\\\[^\\/\s]+\\[^\\/\s]+"""
)


def validate_text(text: str) -> None:
    """Reject common local path tokens without echoing their contents."""
    # A comma may introduce a second path directly after a link.
    for field in text.split(","):
        if _LOCAL.search(_WEB.sub(" ", field)):
            raise ValueError("Personal path in portable text")

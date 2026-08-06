#!/usr/bin/python3
"""Open a new Claude.app chat, optionally prefilling the composer.

Invoked by the Alfred workflow as:  /usr/bin/python3 ./bin/new_chat.py "$1"

The shebang is present for direct invocation during development only; Alfred
names the interpreter explicitly so this file's executable bit is irrelevant.
"""

import subprocess
import sys
from urllib.parse import quote

BASE_URL = "claude://claude.ai/new"
LIMIT_UTF16_UNITS = 14336
NOT_INSTALLED_MESSAGE = "Claude.app not found. Install it from https://claude.ai/download"


def _truncate(text):
    """Truncate to the app's limit, counted in UTF-16 code units.

    Claude.app applies ``t.slice(0, 14336)`` to a JavaScript string, which counts
    UTF-16 code units. Python counts code points, so any astral character (emoji,
    CJK extension blocks) is one code point but two units. Counting code points
    here would pass a 14336-emoji message through untouched and let the app
    silently discard half of it.

    Deliberate divergence: a slice at the limit can land between the halves of a
    surrogate pair. The app emits the resulting lone surrogate; errors="ignore"
    drops the partial character instead, since a lone surrogate would make
    quote() raise UnicodeEncodeError.
    """
    units = text.encode("utf-16-le")
    if len(units) <= LIMIT_UTF16_UNITS * 2:
        return text
    return units[: LIMIT_UTF16_UNITS * 2].decode("utf-16-le", errors="ignore")


def build_url(text):
    """Build the claude:// deep link for the given message text.

    Encodes exactly once. Claude.app decodes ``q`` and re-encodes it into the
    https://claude.ai/new URL itself, so encoding twice would deliver literal
    percent-escapes into the composer.
    """
    text = _truncate(text.strip())
    if not text:
        return BASE_URL
    return BASE_URL + "?q=" + quote(text, safe="")


def main(argv):
    """Open the deep link. Returns the intended process exit code.

    No separate installation probe is needed: `open` exits non-zero with
    kLSApplicationNotFoundErr when nothing is registered for the claude:// scheme.

    Prints nothing on success. The workflow's Post Notification object is gated on
    non-empty output, so stray stdout would surface as an empty notification.
    """
    text = argv[1] if len(argv) > 1 else ""
    if subprocess.call(["/usr/bin/open", build_url(text)]) != 0:
        print(NOT_INSTALLED_MESSAGE)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

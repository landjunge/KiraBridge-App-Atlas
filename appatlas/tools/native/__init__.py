"""Small reviewed helpers on Apple frameworks, for apps without a command line companion.

Each is a fixed JavaScript-for-Automation file beside this module: it takes its values as
arguments, evaluates none of them, opens no window and asks for no permission. A card can only
name one of these programs and one of the operations the file itself lists.
"""

from pathlib import Path

from ...flags import FLAGS, STRICT

FILES = {"atlas-accounts": "accounts.js", "atlas-certificate": "certificate.js", "atlas-colorsync": "colorsync.js",
         "atlas-dictionary": "dictionary.js", "atlas-fonts": "fonts.js", "atlas-pdf": "pdf.js"}
TOOLS = {"macos": {name: str(Path(__file__).parent / file) for name, file in FILES.items()}}

FLAGS.update({name: set() for name in FILES})
STRICT.update(FILES)

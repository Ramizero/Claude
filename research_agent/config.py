import os
from pathlib import Path

MAX_DOCS_PER_PORTAL = 2
OUTPUT_BASE_DIR = Path("~/Research").expanduser()

# Path to your Chrome user data directory.
# Linux:  ~/.config/google-chrome
# macOS:  ~/Library/Application Support/Google/Chrome
# Windows: %LOCALAPPDATA%/Google/Chrome/User Data
CHROME_USER_DATA_DIR = os.environ.get(
    "CHROME_USER_DATA_DIR",
    str(Path("~/.config/google-chrome").expanduser()),
)

# Paste the extension ID from chrome://extensions (click "Details" on Claude in Chrome)
CLAUDE_EXTENSION_ID = os.environ.get("CLAUDE_EXTENSION_ID", "")

# Anthropic API key — only used for self-healing when Playwright actions fail
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

PORTALS = [
    {"id": "clsa",      "name": "CLSA",                "url": "https://www.clsa.com/research",           "enabled": True},
    {"id": "merrill",   "name": "Merrill Lynch / BofA", "url": "https://www.bofasecurities.com",          "enabled": True},
    {"id": "hsbc",      "name": "HSBC Research",        "url": "https://research.hsbc.com",               "enabled": True},
    {"id": "jefferies", "name": "Jefferies",            "url": "https://www.jefferies.com/research",      "enabled": True},
    {"id": "ubs",       "name": "UBS Neo",              "url": "https://neo.ubs.com",                     "enabled": True},
    {"id": "barclays",  "name": "Barclays Live",        "url": "https://live.barcap.com",                 "enabled": True},
    {"id": "citi",      "name": "Citi Velocity",        "url": "https://www.citivelocity.com",            "enabled": True},
    {"id": "jpmorgan",  "name": "JPMorgan Markets",     "url": "https://markets.jpmorgan.com",            "enabled": True},
    {"id": "gs",        "name": "Goldman Sachs Marquee","url": "https://marquee.gs.com",                  "enabled": True},
    {"id": "nomura",    "name": "Nomura Now",           "url": "https://www.nomuranow.com",               "enabled": True},
    {"id": "ms",        "name": "Morgan Stanley",       "url": "https://www.morganstanley.com/research",  "enabled": True},
    {"id": "smbc",      "name": "SMBC Nikko",           "url": "https://www.smbcnikko.co.jp/en/research", "enabled": True},
]

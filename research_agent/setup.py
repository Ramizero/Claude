#!/usr/bin/env python3
"""One-time setup: install dependencies and prepare the environment."""

import subprocess
import sys
from pathlib import Path


def check_python():
    if sys.version_info < (3, 10):
        print(f"ERROR: Python 3.10+ required. You have {sys.version}")
        sys.exit(1)
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor}")


def install_deps():
    print("\nInstalling Python dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    print("✓ Dependencies installed")


def install_playwright():
    print("\nInstalling Playwright Chrome browser...")
    subprocess.check_call(["playwright", "install", "chrome"])
    print("✓ Playwright Chrome installed")


def create_dirs():
    research_dir = Path("~/Research").expanduser()
    research_dir.mkdir(exist_ok=True)
    print(f"✓ Output directory ready: {research_dir}")

    learnings = Path(__file__).parent / "learnings.json"
    if not learnings.exists():
        learnings.write_text("{}\n")
        print("✓ learnings.json initialised")


def print_checklist():
    print("""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Setup complete! Manual steps before first run:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  1. Close Chrome completely (Playwright needs exclusive profile access)

  2. Install "Claude in Chrome" extension:
     https://chromewebstore.google.com/detail/claude/ghbmnnjooekpmoecnnnilnnbdlolhkhi

  3. Open Chrome and log into each research portal:
     CLSA, Merrill Lynch, HSBC, Jefferies, UBS Neo,
     Barclays Live, Citi Velocity, JPMorgan Markets,
     Goldman Sachs Marquee, Nomura Now, Morgan Stanley, SMBC Nikko

  4. Log into Claude.ai in Chrome

  5. Open chrome://extensions, click "Details" on Claude in Chrome,
     copy the Extension ID, and paste it into config.py:
       CLAUDE_EXTENSION_ID = "your-extension-id-here"

  6. Add your Anthropic API key to config.py (used only for self-healing):
       ANTHROPIC_API_KEY = "sk-ant-..."
     Or set it as an environment variable: export ANTHROPIC_API_KEY=...

  7. Close Chrome again, then run:
       python main.py "your research query"
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")


if __name__ == "__main__":
    check_python()
    install_deps()
    install_playwright()
    create_dirs()
    print_checklist()

"""
Launch Chrome with the user's real profile so that:
- Portal logins (cookies) are preserved
- The "Claude in Chrome" extension is loaded
"""

from pathlib import Path

from playwright.async_api import async_playwright, BrowserContext

import config
from utils import logger


async def launch() -> tuple:
    """
    Returns (playwright_instance, browser_context).
    Caller must close both when done.
    """
    user_data_dir = Path(config.CHROME_USER_DATA_DIR).expanduser()
    if not user_data_dir.exists():
        raise FileNotFoundError(
            f"Chrome user data directory not found: {user_data_dir}\n"
            "Update CHROME_USER_DATA_DIR in config.py."
        )

    logger.info(f"Launching Chrome with profile: {user_data_dir}")

    pw = await async_playwright().start()
    context: BrowserContext = await pw.chromium.launch_persistent_context(
        user_data_dir=str(user_data_dir),
        channel="chrome",
        headless=False,
        args=["--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"],
        slow_mo=50,
    )
    return pw, context

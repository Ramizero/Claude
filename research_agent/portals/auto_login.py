"""
Detect login pages and handle them automatically when Chrome has saved credentials,
or pause and ask the user to log in manually.
"""

from playwright.async_api import Page

from intelligence import self_heal, learnings
from utils import logger

_PASSWORD_FIELD = "input[type='password']"
_SUBMIT_SELECTORS = [
    "button[type='submit']",
    "input[type='submit']",
    "button:has-text('Log in')",
    "button:has-text('Login')",
    "button:has-text('Sign in')",
    "button:has-text('Sign In')",
]


async def check_and_handle(page: Page, portal_id: str):
    """
    If the current page looks like a login page, try to submit it.
    If credentials are not pre-filled, pause for the user.
    """
    try:
        pwd_field = page.locator(_PASSWORD_FIELD).first
        if await pwd_field.count() == 0:
            return  # Not a login page

        logger.step("Login page detected")

        # Check if the password field already has a value (Chrome auto-filled)
        value = await pwd_field.input_value(timeout=2000)
        if not value:
            # Check learnings for a known login trigger
            cached_trigger = learnings.get(portal_id, "login_trigger")
            if cached_trigger:
                try:
                    await page.locator(cached_trigger).first.click(timeout=5000)
                    await page.wait_for_load_state("networkidle", timeout=15000)
                    logger.success("Logged in via cached trigger")
                    return
                except Exception:
                    pass

            logger.warn(
                "Login credentials not pre-filled. "
                "Please log in manually in the browser window, then press Enter here."
            )
            input()
            return

        # Credentials are pre-filled — find and click the submit button
        clicked = False
        for sel in _SUBMIT_SELECTORS:
            btn = page.locator(sel).first
            if await btn.count() > 0:
                await btn.click()
                clicked = True
                learnings.update(portal_id, "login_trigger", sel)
                break

        if not clicked:
            suggestion = await self_heal.suggest(page, "click the login / submit button")
            if suggestion.selector:
                await page.locator(suggestion.selector).first.click()
                learnings.update(portal_id, "login_trigger", suggestion.selector)
            else:
                logger.warn("Could not find login button. Please log in manually then press Enter.")
                input()
                return

        await page.wait_for_load_state("networkidle", timeout=20000)
        logger.success("Login submitted")

    except Exception as exc:
        logger.warn(f"Auto-login check failed ({exc}). Continuing anyway.")

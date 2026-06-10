"""
Interact with the Claude in Chrome sidebar extension.

The extension injects an iframe into the host page. We locate it by URL pattern,
send a high-level search goal in natural language, and use a MutationObserver
(event-driven) to detect when the streamed response finishes.
"""

import asyncio
import re

from playwright.async_api import Page, Frame

import config
from intelligence import self_heal, learnings
from utils import logger

_SEARCH_PROMPT = (
    "Search this portal for research documents about: '{query}'. "
    "Identify the 2 most relevant documents. "
    "Reply with ONLY the following format — nothing else:\n"
    "Title 1 | URL 1\n"
    "Title 2 | URL 2"
)

_STREAM_DONE_JS = """
(selector) => new Promise((resolve, reject) => {
    const maxWait = 90000;
    const stable = 1500;
    let timer;
    let deadline = setTimeout(() => reject(new Error('timeout')), maxWait);

    function attach() {
        const el = document.querySelector(selector);
        if (!el) {
            setTimeout(attach, 500);
            return;
        }
        // Resolve after text stops changing for `stable` ms
        new MutationObserver(() => {
            clearTimeout(timer);
            timer = setTimeout(() => {
                clearTimeout(deadline);
                resolve(el.innerText);
            }, stable);
        }).observe(el, { childList: true, subtree: true, characterData: true });
        // Kick off the timer immediately in case element is already stable
        timer = setTimeout(() => { clearTimeout(deadline); resolve(el.innerText); }, stable);
    }
    attach();
})
"""

_RESPONSE_SELECTORS = [
    ".message.assistant:last-child",
    "[data-testid='assistant-message']:last-child",
    ".claude-response:last-child",
    "[role='assistant']:last-child",
]

_INPUT_SELECTORS = [
    "textarea",
    "[contenteditable='true']",
    "input[type='text']",
]


class ExtensionNotFoundError(Exception):
    pass


async def _get_sidebar_frame(page: Page, timeout: float = 15.0) -> Frame:
    """Wait for the Claude extension iframe to appear and return it."""
    if not config.CLAUDE_EXTENSION_ID:
        raise ExtensionNotFoundError(
            "CLAUDE_EXTENSION_ID is not set in config.py. "
            "Open chrome://extensions, click Details on Claude in Chrome, and copy the ID."
        )

    pattern = re.compile(r"chrome-extension://" + re.escape(config.CLAUDE_EXTENSION_ID))
    deadline = asyncio.get_event_loop().time() + timeout

    while asyncio.get_event_loop().time() < deadline:
        frame = page.frame(url=pattern)
        if frame:
            return frame
        await asyncio.sleep(0.5)

    raise ExtensionNotFoundError(
        "Claude in Chrome sidebar iframe not found. "
        "Please open the sidebar manually (click the Claude icon in the toolbar), then press Enter."
    )


async def _open_sidebar(page: Page):
    """Try to open the Claude sidebar by clicking the extension action button."""
    try:
        # The extension icon in the toolbar is not directly clickable via Playwright,
        # but the extension may respond to a keyboard shortcut or toolbar button.
        # As a best-effort, navigate to the extension's background page isn't possible,
        # so we pause and ask the user if the sidebar doesn't appear automatically.
        await page.wait_for_function(
            f"!!document.querySelector('iframe[src*=\"chrome-extension://{config.CLAUDE_EXTENSION_ID}\"]')",
            timeout=5000,
        )
    except Exception:
        pass  # Will be caught when we try to find the frame


async def find_top_docs(page: Page, query: str) -> list[dict]:
    """
    Open the Claude in Chrome sidebar, send a search goal, wait for the response,
    and return a list of {title, url} dicts (up to MAX_DOCS_PER_PORTAL).
    """
    await _open_sidebar(page)

    try:
        frame = await _get_sidebar_frame(page)
    except ExtensionNotFoundError:
        logger.warn("Sidebar not found — please open it manually and press Enter.")
        input()
        frame = await _get_sidebar_frame(page, timeout=30.0)

    # Find the input box
    input_el = None
    for sel in _INPUT_SELECTORS:
        el = frame.locator(sel).last
        if await el.count() > 0:
            input_el = el
            break

    if input_el is None:
        raise ExtensionNotFoundError("Could not find input box in Claude sidebar.")

    prompt = _SEARCH_PROMPT.format(query=query)
    await input_el.click()
    await input_el.fill(prompt)
    await input_el.press("Enter")

    # Event-driven: MutationObserver fires when streaming response stabilises
    response_text = None
    for response_sel in _RESPONSE_SELECTORS:
        try:
            response_text = await frame.evaluate(_STREAM_DONE_JS, response_sel)
            if response_text and response_text.strip():
                break
        except Exception:
            continue

    if not response_text:
        logger.warn("Could not read Claude sidebar response. Trying self-heal.")
        suggestion = await self_heal.suggest(page, "find the response text in Claude sidebar")
        if suggestion.selector:
            try:
                response_text = await frame.locator(suggestion.selector).last.inner_text(timeout=10000)
            except Exception:
                pass

    if not response_text:
        logger.error("No response from Claude sidebar.")
        return []

    return _parse_response(response_text)


def _parse_response(text: str) -> list[dict]:
    """Parse 'Title | URL' lines from Claude's response."""
    docs = []
    for line in text.strip().splitlines():
        line = line.strip()
        if "|" in line:
            parts = line.split("|", 1)
            title = parts[0].strip().lstrip("-• 0123456789.")
            url = parts[1].strip()
            if url.startswith("http"):
                docs.append({"title": title, "url": url})
        elif line.startswith("http"):
            docs.append({"title": "", "url": line})

    return docs[:config.MAX_DOCS_PER_PORTAL]

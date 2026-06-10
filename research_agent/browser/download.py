"""
Download a document from the current page.

Strategy (in order):
  1. Cached selector from learnings.json (learned from previous runs)
  2. Generic heuristic selectors (PDF links, Download buttons)
  3. Self-heal: ask Claude API what to click
  4. CDP Page.printToPDF fallback (always works, captures the rendered page)
"""

import asyncio
import base64
from pathlib import Path

from playwright.async_api import Page

from intelligence import self_heal, learnings
from utils import logger

_GENERIC_SELECTORS = [
    "a[href$='.pdf']",
    "a[href*='/pdf/']",
    "a[href*='download']",
    "button:has-text('Download PDF')",
    "button:has-text('Download')",
    "a:has-text('Download PDF')",
    "a:has-text('Download')",
    "a:has-text('PDF')",
    "[aria-label*='Download']",
    "[title*='Download']",
]


async def _try_native_download(page: Page, selector: str, output_path: Path) -> bool:
    """
    Try clicking `selector` and capturing the resulting download event.
    Returns True on success, False if no download occurred within timeout.
    """
    try:
        el = page.locator(selector).first
        if await el.count() == 0:
            return False

        async with page.expect_download(timeout=20_000) as dl_info:
            await el.click()

        download = await dl_info.value
        await download.save_as(str(output_path))
        return True
    except Exception:
        return False


async def _print_to_pdf(page: Page, output_path: Path):
    """CDP fallback: print the full rendered page to PDF."""
    cdp = await page.context.new_cdp_session(page)
    result = await cdp.send("Page.printToPDF", {
        "landscape": False,
        "printBackground": True,
        "paperWidth": 8.5,
        "paperHeight": 11,
        "marginTop": 0.4,
        "marginBottom": 0.4,
        "marginLeft": 0.4,
        "marginRight": 0.4,
        "preferCSSPageSize": True,
    })
    output_path.write_bytes(base64.b64decode(result["data"]))


async def get(page: Page, output_path: Path, portal_id: str):
    """Download the document on the current page to output_path."""

    # 1. Try cached selector
    cached = learnings.get(portal_id, "download_selector")
    if cached:
        logger.step(f"Trying cached download selector: {cached}")
        if await _try_native_download(page, cached, output_path):
            learnings.record_success(portal_id, "download_selector", cached)
            logger.success(f"Downloaded via cached selector → {output_path.name}")
            return

    # 2. Try generic heuristics
    for sel in _GENERIC_SELECTORS:
        if await _try_native_download(page, sel, output_path):
            learnings.update(portal_id, "download_selector", sel)
            logger.success(f"Downloaded via heuristic selector → {output_path.name}")
            return

    # 3. Self-heal: ask Claude API
    suggestion = await self_heal.suggest(
        page,
        "download or save this document as a PDF file",
        extra_context=f"Portal: {portal_id}",
    )
    if suggestion.selector:
        logger.step(f"Self-heal suggested selector: {suggestion.selector}")
        if await _try_native_download(page, suggestion.selector, output_path):
            learnings.update(portal_id, "download_selector", suggestion.selector)
            logger.success(f"Downloaded via self-heal → {output_path.name}")
            return
    elif suggestion.reason:
        logger.warn(f"Self-heal: {suggestion.reason}")

    # 4. CDP print-to-PDF (always works)
    logger.step("Falling back to CDP print-to-PDF")
    await _print_to_pdf(page, output_path)
    logger.success(f"Page printed to PDF → {output_path.name}")

"""
Open Claude.ai in a new tab, upload all downloaded PDFs,
and submit a synthesis prompt. Leave the tab open for the user to read.
"""

from pathlib import Path

from playwright.async_api import BrowserContext

from intelligence import self_heal
from utils import logger


def _build_prompt(query: str, n_docs: int) -> str:
    return (
        f"I have uploaded {n_docs} research documents from financial research portals "
        f"on the topic: \"{query}\".\n\n"
        "Please produce an integrated research report that:\n"
        "1. Synthesises the key findings and main thesis from each source\n"
        "2. Identifies consensus views vs. divergent or contrarian opinions\n"
        "3. Highlights key data points, forecasts, and price targets\n"
        "4. Notes any important risks or caveats mentioned\n"
        "5. Attributes specific claims to their source documents\n\n"
        "Structure the report with clear sections and a brief executive summary at the top."
    )


async def run(context: BrowserContext, pdf_paths: list[Path], query: str):
    if not pdf_paths:
        logger.warn("No PDFs to upload — skipping synthesis.")
        return

    logger.info(f"Opening Claude.ai to synthesise {len(pdf_paths)} documents…")
    page = await context.new_page()
    await page.goto("https://claude.ai/new", wait_until="domcontentloaded")

    # Wait for the composer to appear
    try:
        await page.wait_for_selector(
            "[contenteditable='true'], textarea, [data-testid='composer-input']",
            timeout=20000,
        )
    except Exception:
        logger.warn("Claude.ai composer not found — trying self-heal.")
        suggestion = await self_heal.suggest(page, "find the message input box on Claude.ai")
        if not suggestion.selector:
            logger.error("Cannot locate Claude.ai input. Open it manually.")
            return

    # Upload files — use expect_file_chooser (event-driven)
    logger.step(f"Uploading {len(pdf_paths)} PDFs…")
    try:
        attach_btn = page.locator(
            "button[aria-label*='ttach'], "
            "button[aria-label*='ile'], "
            "button[data-testid*='attach'], "
            "label[data-testid*='attach']"
        ).first

        if await attach_btn.count() > 0:
            async with page.expect_file_chooser(timeout=10000) as fc_info:
                await attach_btn.click()
            chooser = await fc_info.value
            await chooser.set_files([str(p) for p in pdf_paths])
        else:
            # Fallback: set files directly on the hidden file input
            file_input = page.locator("input[type='file']").first
            await file_input.set_input_files([str(p) for p in pdf_paths])

        # Wait for upload indicators to appear
        await page.wait_for_timeout(3000)
        logger.success(f"Uploaded {len(pdf_paths)} files")

    except Exception as exc:
        logger.warn(f"File upload failed ({exc}). Trying self-heal.")
        suggestion = await self_heal.suggest(page, "attach or upload PDF files on Claude.ai")
        if suggestion.selector:
            async with page.expect_file_chooser(timeout=10000) as fc_info:
                await page.locator(suggestion.selector).first.click()
            chooser = await fc_info.value
            await chooser.set_files([str(p) for p in pdf_paths])
            await page.wait_for_timeout(3000)
        else:
            logger.error("Cannot upload files. Please attach them manually.")

    # Type and submit the synthesis prompt
    prompt_text = _build_prompt(query, len(pdf_paths))

    try:
        composer = page.locator(
            "[contenteditable='true'], [data-testid='composer-input'], textarea"
        ).last
        await composer.click()
        await composer.fill(prompt_text)
        await page.keyboard.press("Enter")
        logger.success("Synthesis prompt submitted — Claude.ai is generating your report.")
    except Exception as exc:
        logger.warn(f"Could not submit prompt ({exc}). Please submit it manually.")
        logger.info(f"\nPrompt to paste:\n{prompt_text}")

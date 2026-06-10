#!/usr/bin/env python3
"""
Research Agent — main entry point.

Usage:
    python main.py "global deliveries of gas turbines"
    python main.py   # interactive mode
"""

import asyncio
import sys
from pathlib import Path

import config
from browser import session, extension, download
from portals import auto_login
from synthesis import claude_upload
from utils import logger, naming


async def run(query: str):
    output_dir = naming.make_output_dir(query)
    logger.info(f"Output folder: {output_dir}")

    all_pdfs: list[Path] = []
    enabled_portals = [p for p in config.PORTALS if p.get("enabled", True)]

    pw, context = await session.launch()

    try:
        page = await context.new_page()

        for portal in enabled_portals:
            logger.portal(portal["name"])

            try:
                # Navigate to portal
                logger.step(f"Navigating to {portal['url']}")
                await page.goto(portal["url"], wait_until="domcontentloaded", timeout=30000)

                # page.on("response") — intercept XHR to detect when content has loaded
                content_loaded = asyncio.Event()

                def on_response(response):
                    if response.status == 200 and any(
                        kw in response.url for kw in ["search", "api", "query", "results"]
                    ):
                        content_loaded.set()

                page.on("response", on_response)

                # Auto-login if needed
                await auto_login.check_and_handle(page, portal["id"])

                # Ask Claude sidebar to find top documents
                logger.step("Asking Claude sidebar to find top documents…")
                docs = await extension.find_top_docs(page, query)

                page.remove_listener("response", on_response)

                if not docs:
                    logger.warn("No documents found — skipping portal.")
                    continue

                logger.info(f"Found {len(docs)} document(s)")

                # Download each document
                for i, doc in enumerate(docs, start=1):
                    title = doc.get("title") or f"doc {i}"
                    url = doc["url"]
                    filename = naming.doc_filename(portal["id"], i)
                    output_path = output_dir / filename

                    logger.step(f"[{i}/{len(docs)}] {title[:60]}")

                    try:
                        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                        await download.get(page, output_path, portal["id"])
                        all_pdfs.append(output_path)
                    except Exception as exc:
                        logger.error(f"Failed to download '{title}': {exc}")

            except Exception as exc:
                logger.error(f"Portal {portal['name']} failed: {exc}")
                from intelligence import learnings as _learnings
                _learnings.mark_needs_review(portal["id"], str(exc))

            # Small jitter between portals to avoid bot detection
            await asyncio.sleep(1.5)

        # Synthesis
        logger.info(f"\nAll portals done. {len(all_pdfs)} PDF(s) collected.")
        if all_pdfs:
            await claude_upload.run(context, all_pdfs, query)
        else:
            logger.warn("No PDFs collected — nothing to synthesise.")

        logger.success("Done! Check your Claude.ai tab for the synthesis report.")
        logger.info("Press Ctrl+C when you are finished reading.")

        # Keep browser open so user can read the report
        await asyncio.sleep(3600)

    except KeyboardInterrupt:
        pass
    finally:
        await context.close()
        await pw.stop()


def main():
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = input("Enter research query: ").strip()
        if not query:
            print("No query provided. Exiting.")
            sys.exit(1)

    if not config.CLAUDE_EXTENSION_ID:
        print(
            "\nERROR: CLAUDE_EXTENSION_ID is not set.\n"
            "Open chrome://extensions, click 'Details' on Claude in Chrome, "
            "and paste the ID into config.py.\n"
        )
        sys.exit(1)

    asyncio.run(run(query))


if __name__ == "__main__":
    main()

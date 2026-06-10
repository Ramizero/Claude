"""
When Playwright actions fail, capture a screenshot + HTML and ask Claude API
what selector/action to try next.
"""

import json
from base64 import b64encode
from dataclasses import dataclass

import anthropic

import config
from utils import logger

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        if not config.ANTHROPIC_API_KEY:
            raise RuntimeError(
                "ANTHROPIC_API_KEY not set. Add it to config.py or set the env var."
            )
        _client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    return _client


@dataclass
class Suggestion:
    selector: str | None
    action: str | None   # "click" | "fill" | "press"
    value: str | None
    reason: str | None


async def suggest(page, goal: str, extra_context: str = "") -> Suggestion:
    """
    Take a screenshot of the current page and ask Claude API what to do
    to achieve `goal`. Returns a Suggestion with a selector and action to try.
    """
    logger.step(f"Self-heal: asking Claude API how to '{goal}'")

    screenshot_bytes = await page.screenshot(type="png")
    screenshot_b64 = b64encode(screenshot_bytes).decode()

    try:
        html_snippet = await page.locator("body").inner_html(timeout=5000)
        html_snippet = html_snippet[:8000]
    except Exception:
        html_snippet = "(could not retrieve HTML)"

    prompt = (
        f"Goal: {goal}\n"
        + (f"Context: {extra_context}\n" if extra_context else "")
        + "\nHere is a screenshot of the current browser page and a snippet of its HTML.\n"
        "What Playwright selector and action should I use to accomplish the goal?\n\n"
        'Reply as JSON only — no markdown, no explanation:\n'
        '{"selector": "css or xpath selector", "action": "click|fill|press", "value": "text to fill or key to press (omit if click)"}\n'
        'If it is impossible or the goal is already achieved, reply:\n'
        '{"selector": null, "reason": "short explanation"}'
    )

    try:
        response = _get_client().messages.create(
            model="claude-sonnet-4-6",
            max_tokens=256,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": screenshot_b64,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }],
        )
        raw = response.content[0].text.strip()
        data = json.loads(raw)
        return Suggestion(
            selector=data.get("selector"),
            action=data.get("action"),
            value=data.get("value"),
            reason=data.get("reason"),
        )
    except Exception as exc:
        logger.warn(f"Self-heal Claude API call failed: {exc}")
        return Suggestion(selector=None, action=None, value=None, reason=str(exc))

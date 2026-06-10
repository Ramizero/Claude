import re
from datetime import datetime
from pathlib import Path

import config


def query_to_slug(query: str) -> str:
    slug = query.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_-]+", "_", slug)
    return slug[:60].strip("_")


def make_output_dir(query: str) -> Path:
    slug = query_to_slug(query)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    folder = config.OUTPUT_BASE_DIR / f"{slug}_{timestamp}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def doc_filename(portal_id: str, index: int) -> str:
    return f"{portal_id}_{index:02d}.pdf"

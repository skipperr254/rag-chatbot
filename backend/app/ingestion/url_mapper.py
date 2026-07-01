from pathlib import Path
from typing import Callable, Optional

# A UrlMapper turns a document's path (relative to the ingestion root) into
# the canonical live URL for that document, or None if no mapping is known.
# Callers inject the mapper that matches whatever doc source they're
# ingesting -- the chunker/loader never hardcode a specific doc site.
UrlMapper = Callable[[Path], Optional[str]]


def no_op_mapper(relative_path: Path) -> Optional[str]:
    return None

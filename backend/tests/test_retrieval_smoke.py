import sys
from pathlib import Path

import pytest

from app.config import settings

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from eval_smoke_test import load_qa_pairs, run_case  # noqa: E402

pytestmark = pytest.mark.skipif(
    not settings.voyage_api_key,
    reason="VOYAGE_API_KEY not configured -- retrieval smoke test needs live embed/rerank calls",
)

qa_pairs = load_qa_pairs()


@pytest.mark.parametrize("case", qa_pairs, ids=[c["question"] for c in qa_pairs])
def test_retrieval_finds_expected_source(case):
    ranked = run_case(case["question"])
    got = [c.source_file for c in ranked]
    assert any(case["expected_source_contains"] in source for source in got), (
        f"expected a source containing {case['expected_source_contains']!r}, got {got}"
    )

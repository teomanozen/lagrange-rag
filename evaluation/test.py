import json
from pathlib import Path
from pydantic import BaseModel, Field

TEST_FILE = str(Path(__file__).parent / "tests.jsonl")


class TestQuestion(BaseModel):
    """A test question with expected keywords and reference answer."""

    question: str = Field(description="The question to ask the RAG system")
    keywords: list[str] = Field(description="Keywords that must appear in retrieved context")
    reference_answer: str = Field(description="The reference answer for this question")
    category: str = Field(description="Question category (e.g., direct_fact, spanning, temporal)")

    # Added for Lagrange Logistics. All optional, so older test files still load.
    id: str = Field(default="", description="Trap or question id, e.g. 'S1' or 'DF-C03b'")
    history: list[dict] = Field(default_factory=list, description="Earlier messages (conversational questions only)")
    source_docs: list[str] = Field(default_factory=list, description="Documents that contain the answer")
    confusers: list[str] = Field(default_factory=list, description="Documents that look relevant but mislead")
    doc_types: list[str] = Field(default_factory=list, description="Folders the answer lives in (type routing)")


def load_tests(path: str = TEST_FILE) -> list[TestQuestion]:
    """Load test questions from a JSONL file (default: evaluation/tests.jsonl).

    The path parameter fixes eval.py's CLI, which calls load_tests("tests.jsonl").
    A relative path is resolved next to this file.
    """
    p = Path(path)
    if not p.is_absolute():
        p = Path(__file__).parent / p
    tests = []
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                tests.append(TestQuestion(**json.loads(line)))
    return tests
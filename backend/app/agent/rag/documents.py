from __future__ import annotations

from pathlib import Path


def load_markdown_documents(knowledge_path: Path) -> list[tuple[str, str]]:
    """Load the small, human-editable knowledge base used in class."""
    knowledge_path.mkdir(parents=True, exist_ok=True)
    return [(file.stem, file.read_text(encoding="utf-8")) for file in sorted(knowledge_path.glob("*.md"))]

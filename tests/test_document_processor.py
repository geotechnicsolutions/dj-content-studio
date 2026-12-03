"""Tests for load_knowledge(). Run with:  python -m pytest"""

import pytest

from src.document_processor import KnowledgeLoadError, load_knowledge


def test_loads_valid_markdown(tmp_path):
    # tmp_path is a temporary folder pytest creates and deletes for us.
    file = tmp_path / "dj.md"
    file.write_text("# DJ Nova\nMelodic techno – Münchner DJ", encoding="utf-8")
    assert load_knowledge(file) == "# DJ Nova\nMelodic techno – Münchner DJ"


def test_missing_file_gives_clear_error(tmp_path):
    with pytest.raises(KnowledgeLoadError, match="not found"):
        load_knowledge(tmp_path / "does_not_exist.md")


def test_empty_file_gives_clear_error(tmp_path):
    file = tmp_path / "empty.md"
    file.write_text("   \n\n", encoding="utf-8")
    with pytest.raises(KnowledgeLoadError, match="empty"):
        load_knowledge(file)


def test_non_markdown_file_is_rejected(tmp_path):
    file = tmp_path / "notes.txt"
    file.write_text("hello", encoding="utf-8")
    with pytest.raises(KnowledgeLoadError, match="Markdown"):
        load_knowledge(file)


def test_non_utf8_file_is_rejected(tmp_path):
    file = tmp_path / "latin1.md"
    file.write_bytes("Münchner".encode("latin-1"))
    with pytest.raises(KnowledgeLoadError, match="UTF-8"):
        load_knowledge(file)


def test_folder_is_rejected(tmp_path):
    folder = tmp_path / "pack.md"
    folder.mkdir()
    with pytest.raises(KnowledgeLoadError, match="folder"):
        load_knowledge(folder)

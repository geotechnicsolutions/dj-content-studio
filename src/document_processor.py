"""
document_processor.py
---------------------
Loads Markdown knowledge packs from disk.

Agreed interface with Angello:
    load_knowledge(path) -> str

The loader deliberately returns the raw Markdown text unchanged.
Angello's prompt code decides how to use it; this module only makes sure
the file exists, is Markdown, is valid UTF-8 and is not empty.
"""

from pathlib import Path


class KnowledgeLoadError(Exception):
    """Raised when a knowledge pack cannot be loaded.

    We use our own exception type so the CLI can catch exactly this error
    and show a friendly message instead of a long Python traceback.
    """


# File endings we accept as Markdown.
ALLOWED_SUFFIXES = {".md", ".markdown"}


def load_knowledge(path) -> str:
    """Read one Markdown knowledge pack and return its text.

    Args:
        path: Path to the Markdown file (str or pathlib.Path).

    Returns:
        The full file content as a string (UTF-8 decoded).

    Raises:
        KnowledgeLoadError: if the file is missing, is a folder, is not
        Markdown, is not valid UTF-8, or is empty / only whitespace.
    """
    # Step 1: turn whatever we got (str or Path) into a Path object.
    file_path = Path(path)

    # Step 2: does the file exist at all?
    if not file_path.exists():
        raise KnowledgeLoadError(f"Knowledge file not found: {file_path}")

    # Step 3: make sure it is a file, not a folder.
    if not file_path.is_file():
        raise KnowledgeLoadError(f"Expected a file but got a folder: {file_path}")

    # Step 4: only accept Markdown files, so nobody passes a PDF by mistake.
    if file_path.suffix.lower() not in ALLOWED_SUFFIXES:
        raise KnowledgeLoadError(
            f"Not a Markdown file (expected .md): {file_path.name}"
        )

    # Step 5: read the file as UTF-8. A wrong encoding raises UnicodeDecodeError,
    # which we translate into our own, clearer error.
    try:
        text = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise KnowledgeLoadError(
            f"File is not valid UTF-8 text: {file_path.name}. "
            "Please save it with UTF-8 encoding."
        )
    except OSError as error:  # e.g. no read permission
        raise KnowledgeLoadError(f"Could not read {file_path.name}: {error}")

    # Step 6: an empty file (or one with only spaces/newlines) is useless context.
    if not text.strip():
        raise KnowledgeLoadError(f"Knowledge file is empty: {file_path.name}")

    return text

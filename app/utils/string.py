import re
import unicodedata


def sanitize_filename(filename: str) -> str:
    """Sanitizes uploaded file name to prevent path traversal attacks."""
    cleaned = unicodedata.normalize("NFKD", filename).encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^\w\s.-]", "", cleaned).strip()
    return cleaned or "document"


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncates text cleanly with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length].rstrip() + "..."

import os
import re


def sanitize_filename(filename: str) -> str:
    """Strip dangerous path traversal characters from upload filenames."""
    clean = os.path.basename(filename)
    clean = re.sub(r"[^\w\.\-\s]", "_", clean)
    return clean.strip() or "unnamed_file"

import os
from pathlib import Path

from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"csv"}
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_MB", "25")) * 1024 * 1024


def allowed_file(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def sanitize_upload_filename(filename: str) -> str:
    """Strip directory traversal and unsafe characters from uploaded filename."""
    cleaned = secure_filename(os.path.basename(filename or ""))
    if not cleaned:
        raise ValueError("Invalid filename.")
    if not allowed_file(cleaned):
        raise ValueError("Only CSV files (.csv) are permitted.")
    return cleaned


def safe_join_directory(base_dir: Path, filename: str) -> Path:
    """Resolve filename strictly inside base_dir to prevent path traversal."""
    base_resolved = base_dir.resolve()
    target = (base_resolved / os.path.basename(filename)).resolve()
    if base_resolved not in target.parents and target != base_resolved:
        raise ValueError("Unsafe file path detected.")
    return target

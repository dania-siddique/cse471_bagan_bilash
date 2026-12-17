"""Safe image uploads, used by profiles, listings and swaps.

The old swap code saved files under the name the user sent (`picture.filename`),
so a file named "../../main.py" could overwrite code. Here we only accept image
extensions, cap the size, and pick a random file name ourselves.
"""
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import ALLOWED_IMAGE_TYPES, MAX_UPLOAD_BYTES, UPLOAD_DIR


class UploadError(ValueError):
    pass


def save_image(upload: UploadFile | None) -> str | None:
    """Save the file and return its path under /static (e.g. 'uploads/ab12.jpg').

    Returns None when no file was chosen. Raises UploadError if it is not acceptable.
    """
    if upload is None or not upload.filename:
        return None
    ext = Path(upload.filename).suffix.lower()
    if ext not in ALLOWED_IMAGE_TYPES:
        raise UploadError("Please upload a JPG, PNG, WEBP or GIF image.")
    data = upload.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise UploadError("Image is too large (max 2 MB).")
    if not data:
        return None
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ext}"
    (UPLOAD_DIR / name).write_bytes(data)
    return f"uploads/{name}"

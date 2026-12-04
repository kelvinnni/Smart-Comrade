"""Institution branding storage.

The Flutter login screen and the PWA both load institution emblems over HTTP,
so branding assets live in a public, narrowly scoped directory instead of the
private uploads area used for student timetable files. Only a URL reference is
stored on the institution record; the file system path never leaves the
backend.
"""
import uuid
from pathlib import Path

from app.core.config import settings

LOGO_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
LOGO_MAX_BYTES = 2 * 1024 * 1024
BRANDING_URL_PREFIX = "/branding"

_MAGIC = {
    b"\x89PNG\r\n\x1a\n": "png",
    b"\xff\xd8\xff": "jpeg",
}


class BrandingError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def branding_root() -> Path:
    root = Path(settings.UPLOAD_DIR or "./uploads").resolve() / "branding"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _extension(filename: str, content: bytes) -> str:
    ext = Path(filename or "").suffix.lower().lstrip(".")
    if ext not in LOGO_EXTENSIONS:
        if any(content.startswith(sig) for sig in _MAGIC):
            ext = "png" if content.startswith(b"\x89PNG") else "jpg"
        elif content[8:12] == b"WEBP":
            ext = "webp"
        else:
            raise BrandingError(
                "Logo must be a PNG, JPEG or WebP image.", 415
            )
    if ext not in LOGO_EXTENSIONS:
        raise BrandingError("Logo must be a PNG, JPEG or WebP image.", 415)
    return ext


def _looks_like_image(content: bytes) -> bool:
    return (
        content.startswith(b"\x89PNG\r\n\x1a\n")
        or content.startswith(b"\xff\xd8\xff")
        or content[8:12] == b"WEBP"
    )


def save_institution_logo(institution_id: str, filename: str, content: bytes) -> str:
    """Persist an emblem and return its public URL path."""
    if not content:
        raise BrandingError("The uploaded logo is empty.")
    if len(content) > LOGO_MAX_BYTES:
        raise BrandingError("Logo must be 2 MB or smaller.", 413)
    if not _looks_like_image(content):
        raise BrandingError("The uploaded file is not a valid image.", 415)

    ext = _extension(filename, content)
    name = f"institution-{institution_id}-{uuid.uuid4().hex}.{ext}"
    (branding_root() / name).write_bytes(content)
    return f"{BRANDING_URL_PREFIX}/{name}"


def delete_institution_logo(logo_url: str | None) -> None:
    """Remove a previously managed emblem. Ignore externally hosted URLs."""
    if not logo_url or not logo_url.startswith(f"{BRANDING_URL_PREFIX}/"):
        return
    name = logo_url.rsplit("/", 1)[-1]
    if not name or "/" in name or ".." in name:
        return
    path = branding_root() / name
    try:
        path.unlink()
    except OSError:
        pass

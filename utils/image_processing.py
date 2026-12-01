"""Image validation, resizing, and safe local storage utilities."""

from io import BytesIO
from pathlib import Path
import uuid
from PIL import Image, ImageOps, UnidentifiedImageError

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
MAX_IMAGE_SIZE = (1024, 1024)
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def save_uploaded_image(uploaded_file, upload_dir: Path | None = None) -> str:
    """Validate, normalize, resize, and save an uploaded image.

    Returns the relative path string from the project root (e.g.
    'data/uploads/<uuid>.jpg'), or raises ValueError if invalid.
    """
    if uploaded_file is None:
        return ""

    raw_bytes = uploaded_file.getvalue()
    if not raw_bytes:
        raise ValueError("Uploaded image file is empty.")

    target_dir = upload_dir or UPLOAD_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(BytesIO(raw_bytes)) as img:
            normalized = ImageOps.exif_transpose(img).convert("RGB")
            normalized.thumbnail(MAX_IMAGE_SIZE, Image.Resampling.LANCZOS)
            filename = f"{uuid.uuid4().hex}.jpg"
            dest_path = target_dir / filename
            normalized.save(dest_path, format="JPEG", quality=88, optimize=True)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Invalid or corrupted image file. Please upload JPG, PNG, or WEBP.") from exc

    try:
        return dest_path.relative_to(BASE_DIR).as_posix()
    except ValueError:
        return str(dest_path)


def resolve_image_path(image_path: str) -> Path | None:
    """Resolve a stored relative or absolute image path if it exists on disk."""
    if not image_path:
        return None
    candidate = Path(image_path)
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    return candidate if candidate.exists() and candidate.is_file() else None

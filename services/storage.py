# services/storage.py
import os, io, uuid, base64, imghdr
from typing import Tuple, Optional
from PIL import Image
from flask import url_for

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "static/uploads")
STATIC_ROUTE = "get_image_by_id"  # Flask endpoint name below

ALLOWED_EXT = {"png","jpg","jpeg","webp"}
MAX_BYTES = int(os.getenv("MAX_UPLOAD_MB", "20")) * 1024 * 1024

def init_storage():
    os.makedirs(UPLOAD_DIR, exist_ok=True)

def _normalize_ext(ext: Optional[str]) -> str:
    if not ext: return "png"
    ext = ext.lower().lstrip(".")
    return "jpg" if ext == "jpeg" else ext

def validate_image_bytes(b: bytes) -> Optional[str]:
    if not b:
        return "Empty file."
    if len(b) > MAX_BYTES:
        return f"File too large. Max {MAX_BYTES//1024//1024} MB."
    # Quick magic check
    kind = imghdr.what(None, b)
    if kind == "jpeg": kind = "jpg"
    if kind not in ALLOWED_EXT:
        return f"Unsupported type: {kind or 'unknown'}. Allowed: {', '.join(sorted(ALLOWED_EXT))}."
    return None

def save_image_bytes(b: bytes, ext_hint: Optional[str] = None) -> Tuple[str, str, str, int, int]:
    """
    Returns (image_id, path, url, width, height)
    """
    err = validate_image_bytes(b)
    if err:
        raise ValueError(err)
    # Confirm/decode via Pillow to avoid corrupted files
    img = Image.open(io.BytesIO(b))
    if img_has_alpha(b):
        img = img.convert("RGBA")
    else:
        img = img.convert("RGB")
    w, h = img.size
    ext = _normalize_ext(ext_hint or img.format or "png")
    if ext not in ALLOWED_EXT:
        ext = "png"
    image_id = str(uuid.uuid4())
    fname = f"{image_id}.{ext}"
    path = os.path.join(UPLOAD_DIR, fname)
    img.save(path, format="PNG" if ext=="png" else "JPEG" if ext in ("jpg","jpeg") else "WEBP")
    # url_for requires app context; we compose route-like path for client (your route will serve it)
    url = f"/api/images/{image_id}"
    return image_id, path, url, w, h

def img_has_alpha(b: bytes) -> bool:
    try:
        return Image.open(io.BytesIO(b)).mode in ("RGBA","LA","P")
    except:
        return False

def load_image_bytes(image_id: str) -> bytes:
    # find file by id.* in upload dir
    for name in os.listdir(UPLOAD_DIR):
        if name.startswith(image_id + "."):
            with open(os.path.join(UPLOAD_DIR, name), "rb") as f:
                return f.read()
    raise FileNotFoundError("Image not found: " + image_id)
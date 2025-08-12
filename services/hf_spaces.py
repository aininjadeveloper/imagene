# services/hf_spaces.py
import os, io, logging, requests, tempfile, base64
from typing import Dict, Any, Tuple, Optional, Union
from PIL import Image
from gradio_client import Client, handle_file

logger = logging.getLogger(__name__)

def _img_bytes_to_tempfile(img_bytes: bytes, preferred_ext: str = ".png") -> str:
    """Write bytes to a NamedTemporaryFile and return its path."""
    # Try to detect format
    ext = preferred_ext
    try:
        img = Image.open(io.BytesIO(img_bytes))
        fmt = (img.format or "").lower()
        if fmt in {"png", "jpeg", "jpg", "webp"}:
            ext = "." + ("jpg" if fmt == "jpeg" else fmt)
    except Exception:
        pass
    f = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
    f.write(img_bytes)
    f.flush()
    f.close()
    return f.name

HF_TOKEN = os.getenv("HF_TOKEN") or None
SPACE_BG = os.getenv("HF_SPACE_BG", "not-lain/background-removal")
SPACE_ENH = os.getenv("HF_SPACE_ENHANCE", "finegrain/finegrain-image-enhancer")
SPACE_FACE = os.getenv("HF_SPACE_FACE", "sczhou/CodeFormer")

def _to_bytes_from_result(result: Any) -> bytes:
    """
    Accepts whatever a Space returns (URL, local path, PIL image, list/tuple, dict) and returns image bytes.
    """
    def _fetch(u: str) -> bytes:
        if u.startswith("http"):
            r = requests.get(u, timeout=120)
            r.raise_for_status()
            return r.content
        if os.path.exists(u):
            with open(u, "rb") as f:
                return f.read()
        raise ValueError(f"Unrecognized output: {u!r}")

    # Unwrap lists/tuples by picking the last non-empty element
    if isinstance(result, (list, tuple)):
        result = next((x for x in reversed(result) if x), result[0])

    if isinstance(result, str):
        return _fetch(result)
    
    if isinstance(result, dict):
        path_or_url = result.get("url") or result.get("path")
        if path_or_url:
            return _fetch(str(path_or_url))
        raise ValueError(f"Dict result missing url/path: {result}")

    if isinstance(result, Image.Image):
        buf = io.BytesIO()
        # prefer PNG to preserve alpha when present
        result.save(buf, format="PNG")
        return buf.getvalue()
    
    # Some objects may have .url or .path attributes
    url = getattr(result, "url", None) or getattr(result, "path", None)
    if url:
        return _fetch(str(url))

    raise ValueError("Could not extract image bytes from Space response")

class HFSpacesService:
    """Thin wrappers around three HF Spaces, each returning unified JSON format."""

    def __init__(self):
        self._bg_client = None
        self._enh_client = None
        self._face_client = None
        self._bg_api_name = "/image"  # for background removal

    def _client(self, space_id: str) -> Client:
        return Client(space_id, hf_token=HF_TOKEN) if HF_TOKEN else Client(space_id)

    def _detect_bg_api_name(self) -> str:
        """not-lain/background-removal exposes multiple apis: image|text|png. We want the upload one → '/image'."""
        try:
            c = self._client(SPACE_BG)
            self._bg_client = c
            self._bg_api_name = "/image"
        except Exception as e:
            logger.warning(f"BG Space detect failed, defaulting to /image: {e}")
            self._bg_api_name = "/image"
        return self._bg_api_name

    def remove_bg(self, image_bytes: bytes) -> Dict[str, Any]:
        try:
            if not image_bytes:
                return {"ok": False, "code": "MISSING_FILE", "message": "image is required"}
                
            if not self._bg_client:
                self._detect_bg_api_name()

            # Create temporary file for background removal
            tmp_path = _img_bytes_to_tempfile(image_bytes, ".png")
            try:
                res = self._bg_client.predict(
                    api_name=self._bg_api_name,  # "/image"
                    image=handle_file(tmp_path),
                )
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                    
            # Space returns (processed_png, original); take first
            if isinstance(res, (list, tuple)) and res:
                res = res[0]
            out_bytes = _to_bytes_from_result(res)
            
            return {
                "ok": True,
                "format": "base64",
                "mime": "image/png",
                "data": base64.b64encode(out_bytes).decode()
            }
        except Exception as e:
            logger.exception("remove_bg failed")
            return {"ok": False, "code": "SPACE_ERROR", "message": str(e)}

    def enhance(self, image_bytes: bytes) -> Dict[str, Any]:
        try:
            if not image_bytes:
                return {"ok": False, "code": "MISSING_FILE", "message": "image is required"}
                
            if not self._enh_client:
                self._enh_client = self._client(SPACE_ENH)

            # Create temporary file for enhancement
            tmp_path = _img_bytes_to_tempfile(image_bytes, ".png")
            try:
                # finegrain/finegrain-image-enhancer uses /process API endpoint
                res = self._enh_client.predict(
                    input_image=handle_file(tmp_path),
                    prompt="enhance image quality, sharp details, professional photo",
                    negative_prompt="blurry, low quality, artifacts, noise",
                    api_name="/process"
                )
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                    
            # Slider output returns before/after; last image is enhanced
            if isinstance(res, (list, tuple)) and res:
                res = res[-1]
            out_bytes = _to_bytes_from_result(res)
            
            return {
                "ok": True,
                "format": "base64",
                "mime": "image/png",
                "data": base64.b64encode(out_bytes).decode()
            }
        except Exception as e:
            logger.exception("enhance failed")
            return {"ok": False, "code": "SPACE_ERROR", "message": str(e)}

    def face_restore(self, image_bytes: bytes) -> Dict[str, Any]:
        try:
            if not image_bytes:
                return {"ok": False, "code": "MISSING_FILE", "message": "image is required"}
                
            if not self._face_client:
                self._face_client = self._client(SPACE_FACE)

            # Create temporary file for CodeFormer
            tmp_path = _img_bytes_to_tempfile(image_bytes, ".png")
            try:
                # sczhou/CodeFormer uses positional arguments, not inputs parameter
                res = self._face_client.predict(
                    handle_file(tmp_path),  # image
                    True,   # face_align
                    True,   # background_enhance
                    True,   # face_upsample
                    2,      # upscale factor
                    0.5,    # codeformer_fidelity
                    api_name="/predict"
                )
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                    
            out_bytes = _to_bytes_from_result(res)
            
            return {
                "ok": True,
                "format": "base64",
                "mime": "image/png",
                "data": base64.b64encode(out_bytes).decode()
            }
        except Exception as e:
            logger.exception("face_restore failed")
            return {"ok": False, "code": "SPACE_ERROR", "message": str(e)}

    def get_status(self) -> Dict[str, Any]:
        return {
            "background_removal": {
                "space": SPACE_BG,
                "api_name": "/image",
                "configured": True
            },
            "enhancement": {
                "space": SPACE_ENH,
                "api_name": "/process",
                "configured": True
            },
            "face_restoration": {
                "space": SPACE_FACE,
                "api_name": "/predict",
                "configured": True
            }
        }

# Global instance
hf_service = HFSpacesService()
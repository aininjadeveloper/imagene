# services/hf_spaces.py
import os, io, logging, requests, tempfile
from typing import Dict, Any, Tuple, Optional, Union
from PIL import Image
from gradio_client import Client, handle_file

logger = logging.getLogger(__name__)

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
        # some Spaces return {"path": "..."}
        if isinstance(u, dict) and "path" in u:
            return _fetch(u["path"])
        raise ValueError(f"Unrecognized output: {u!r}")

    # Unwrap lists/tuples by picking the last non-empty element
    if isinstance(result, (list, tuple)):
        result = next((x for x in reversed(result) if x), result[0])

    if isinstance(result, (str, dict)):
        return _fetch(result)

    if isinstance(result, Image.Image):
        buf = io.BytesIO()
        # prefer PNG to preserve alpha when present
        result.save(buf, format="PNG")
        return buf.getvalue()

    # Some clients wrap in an object with .url or .path
    url = getattr(result, "url", None) or getattr(result, "path", None)
    if url:
        return _fetch(url)

    raise ValueError("Could not extract image bytes from Space response")


class HFSpacesService:

    def __init__(self):
        self._bg_client = None
        self._enh_client = None
        self._face_client = None
        self._bg_api_name = "/image"  # default for this Space

    def _client(self, space_id: str) -> Client:
        return Client(space_id,
                      hf_token=HF_TOKEN) if HF_TOKEN else Client(space_id)

    def _detect_bg_api_name(self) -> str:
        """
        not-lain/background-removal exposes multiple apis: image|text|png.
        We want the upload one → '/image'.
        """
        try:
            c = self._client(SPACE_BG)
            # We could inspect view_api(), but this Space hard-codes api_name="image"
            # in its Interface. Use '/image'.
            self._bg_client = c
            self._bg_api_name = "/image"
        except Exception as e:
            logger.warning(
                f"BG Space detect failed, defaulting to /image: {e}")
            self._bg_api_name = "/image"
        return self._bg_api_name

    def remove_bg(self, image_bytes: bytes) -> Dict[str, Any]:
        try:
            if not image_bytes:
                return {
                    "ok": False,
                    "code": "MISSING_FILE",
                    "message": "image is required"
                }
            if not self._bg_client:
                self._detect_bg_api_name()

            # Call /image with kwarg 'image' (matches Space fn signature)
            res = self._bg_client.predict(
                api_name=self._bg_api_name,  # "/image"
                image=handle_file(io.BytesIO(image_bytes)),
            )
            # Space returns (processed_png, original); take first
            if isinstance(res, (list, tuple)) and res:
                res = res[0]
            out_bytes = _to_bytes_from_result(res)
            return {
                "ok": True,
                "format": "base64",
                "mime": "image/png",
                "data": out_bytes
            }
        except Exception as e:
            logger.exception("remove_bg failed")
            return {"ok": False, "code": "SPACE_ERROR", "message": str(e)}

    def enhance(self, image_bytes: bytes) -> Dict[str, Any]:
        try:
            if not image_bytes:
                return {
                    "ok": False,
                    "code": "MISSING_FILE",
                    "message": "image is required"
                }
            if not self._enh_client:
                self._enh_client = self._client(SPACE_ENH)

            # Finegrain Blocks: process(input_image, ...) → call /predict with kw 'input_image'
            res = self._enh_client.predict(
                api_name="/predict",
                input_image=handle_file(io.BytesIO(image_bytes)),
                # leave all advanced params to defaults
            )
            # Slider output returns before/after; last image is enhanced
            if isinstance(res, (list, tuple)) and res:
                res = res[-1]
            out_bytes = _to_bytes_from_result(res)
            return {
                "ok": True,
                "format": "base64",
                "mime": "image/png",
                "data": out_bytes
            }
        except Exception as e:
            logger.exception("enhance failed")
            return {"ok": False, "code": "SPACE_ERROR", "message": str(e)}

    def face_restore(self, image_bytes: bytes) -> Dict[str, Any]:
        try:
            if not image_bytes:
                return {
                    "ok": False,
                    "code": "MISSING_FILE",
                    "message": "image is required"
                }
            if not self._face_client:
                self._face_client = self._client(SPACE_FACE)

            # CodeFormer Interface requires positional args in this order:
            # [image(filepath), face_align, background_enhance, face_upsample, upscale, fidelity]
            res = self._face_client.predict(
                api_name="/predict",
                inputs=[
                    handle_file(io.BytesIO(image_bytes)),
                    True,  # Pre_Face_Align
                    True,  # Background_Enhance
                    True,  # Face_Upsample
                    2,  # Rescaling_Factor (up to 4)
                    0.5,  # Codeformer_Fidelity (0=quality,1=identity)
                ],
            )
            out_bytes = _to_bytes_from_result(res)
            return {
                "ok": True,
                "format": "base64",
                "mime": "image/png",
                "data": out_bytes
            }
        except Exception as e:
            logger.exception("face_restore failed")
            return {"ok": False, "code": "SPACE_ERROR", "message": str(e)}

    def get_status(self) -> Dict[str, Any]:
        return {
            "background_removal": {
                "space": SPACE_BG,
                "api_name": self._bg_api_name or "/image"
            },
            "enhance": {
                "space": SPACE_ENH,
                "api_name": "/predict"
            },
            "face_restoration": {
                "space": SPACE_FACE,
                "api_name": "/predict"
            },
            "uses_hf_token": bool(HF_TOKEN),
        }


# Global instance
hf_service = HFSpacesService()

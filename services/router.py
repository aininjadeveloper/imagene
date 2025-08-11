"""
Provider routing service - handles primary/fallback logic for AI operations
"""
import os
import base64
import logging
from providers.deepinfra import deepinfra_client, ProviderError
from providers.spaces import spaces_client
from services.io import png_to_base64

logger = logging.getLogger(__name__)

def do_img2img(img_png: bytes, prompt: str, strength: float) -> tuple[bytes, dict]:
    """Image-to-image transformation with provider fallback"""
    provider_used = None
    model_or_space = None
    
    try:
        # Try DeepInfra first
        model = os.getenv("DI_IMG2IMG_MODEL", "stabilityai/stable-diffusion-xl-base-1.0")
        img_b64 = png_to_base64(img_png)
        result = deepinfra_client.img2img(model, prompt, img_b64, strength)
        provider_used = "deepinfra"
        model_or_space = model
        logger.info(f"img2img completed with DeepInfra: {model}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}
        
    except ProviderError as e:
        logger.warning(f"DeepInfra img2img failed: {e}, falling back to Spaces")
        
        # Fallback to Spaces
        space_id = os.getenv("SPACE_IMG2IMG", "akhaliq/stable-diffusion-img2img")
        result = spaces_client.img2img(img_png, prompt, strength, space_id)
        provider_used = "spaces"
        model_or_space = space_id
        logger.info(f"img2img completed with Spaces: {space_id}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}

def do_inpaint(img_png: bytes, mask_png: bytes, prompt: str) -> tuple[bytes, dict]:
    """Image inpainting with provider fallback"""
    provider_used = None
    model_or_space = None
    
    try:
        # Try DeepInfra first
        model = os.getenv("DI_INPAINT_MODEL", "stabilityai/stable-diffusion-xl-base-1.0")
        img_b64 = png_to_base64(img_png)
        mask_b64 = png_to_base64(mask_png)
        result = deepinfra_client.inpaint(model, prompt, img_b64, mask_b64)
        provider_used = "deepinfra"
        model_or_space = model
        logger.info(f"inpaint completed with DeepInfra: {model}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}
        
    except ProviderError as e:
        logger.warning(f"DeepInfra inpaint failed: {e}, falling back to Spaces")
        
        # Fallback to Spaces
        space_id = os.getenv("SPACE_INPAINT", "not-lain/flux-inpainting")
        result = spaces_client.inpaint(img_png, mask_png, prompt, space_id)
        provider_used = "spaces"
        model_or_space = space_id
        logger.info(f"inpaint completed with Spaces: {space_id}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}

def do_remove_bg(img_png: bytes) -> tuple[bytes, dict]:
    """Background removal with provider fallback"""
    provider_used = None
    model_or_space = None
    
    try:
        # Try DeepInfra first
        model = os.getenv("DI_BG_MODEL", "briaai/RMBG-1.4")
        img_b64 = png_to_base64(img_png)
        result = deepinfra_client.remove_bg(model, img_b64)
        provider_used = "deepinfra"
        model_or_space = model
        logger.info(f"remove_bg completed with DeepInfra: {model}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}
        
    except ProviderError as e:
        logger.warning(f"DeepInfra remove_bg failed: {e}, falling back to Spaces")
        
        # Fallback to Spaces
        space_id = os.getenv("SPACE_REMOVE_BG", "not-lain/background-removal")
        result = spaces_client.remove_bg(img_png, space_id)
        provider_used = "spaces"
        model_or_space = space_id
        logger.info(f"remove_bg completed with Spaces: {space_id}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}

def do_upscale(img_png: bytes, scale: int) -> tuple[bytes, dict]:
    """Image upscaling with provider fallback"""
    provider_used = None
    model_or_space = None
    
    try:
        # Try DeepInfra first
        model = os.getenv("DI_UPSCALE_MODEL", "xinntao/Real-ESRGAN")
        img_b64 = png_to_base64(img_png)
        result = deepinfra_client.upscale(model, img_b64, scale)
        provider_used = "deepinfra"
        model_or_space = model
        logger.info(f"upscale completed with DeepInfra: {model}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}
        
    except ProviderError as e:
        logger.warning(f"DeepInfra upscale failed: {e}, falling back to Spaces")
        
        # Fallback to Spaces
        space_id = os.getenv("SPACE_ENHANCE", "finegrain/finegrain-image-enhancer")
        result = spaces_client.enhance(img_png, scale, space_id)
        provider_used = "spaces"
        model_or_space = space_id
        logger.info(f"upscale completed with Spaces: {space_id}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}
"""
Provider routing service - handles primary/fallback logic for AI operations
"""
import os
import base64
import logging
from providers.deepinfra import deepinfra_client, ProviderError
from providers.simple_spaces import simple_spaces_client
from services.io import png_to_base64

logger = logging.getLogger(__name__)

def do_img2img(img_png: bytes, prompt: str, strength: float) -> tuple[bytes, dict]:
    """Image-to-image transformation with provider fallback"""
    provider_used = None
    model_or_space = None
    
    try:
        # Try DeepInfra first (skip for now, models not available)
        # model = os.getenv("DI_IMG2IMG_MODEL", "stabilityai/stable-diffusion-xl-base-1.0") 
        raise ProviderError(503, "DeepInfra img2img models temporarily unavailable")
        
    except ProviderError as e:
        logger.warning(f"DeepInfra img2img failed: {e}, falling back to Spaces")
        
        # Fallback to Simple Spaces
        result = simple_spaces_client.img2img(img_png, prompt, strength)
        provider_used = "spaces"
        model_or_space = "stabilityai/stable-diffusion"
        logger.info(f"img2img completed with Spaces: {model_or_space}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}

def do_inpaint(img_png: bytes, mask_png: bytes, prompt: str) -> tuple[bytes, dict]:
    """Image inpainting with provider fallback"""
    provider_used = None
    model_or_space = None
    
    try:
        # Try DeepInfra first (skip for now, models not available)
        # model = os.getenv("DI_INPAINT_MODEL", "stabilityai/stable-diffusion-xl-base-1.0")
        raise ProviderError(503, "DeepInfra inpaint models temporarily unavailable")
        
    except ProviderError as e:
        logger.warning(f"DeepInfra inpaint failed: {e}, falling back to Spaces")
        
        # Fallback to Simple Spaces
        result = simple_spaces_client.inpaint(img_png, mask_png, prompt)
        provider_used = "spaces"
        model_or_space = "diffusers/stable-diffusion-xl-inpainting"
        logger.info(f"inpaint completed with Spaces: {model_or_space}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}

def do_remove_bg(img_png: bytes) -> tuple[bytes, dict]:
    """Background removal with provider fallback"""
    provider_used = None
    model_or_space = None
    
    try:
        # Try DeepInfra first (skip for now, models not available)
        # model = os.getenv("DI_BG_MODEL", "briaai/RMBG-1.4")
        raise ProviderError(503, "DeepInfra BG models temporarily unavailable")
        
    except ProviderError as e:
        logger.warning(f"DeepInfra remove_bg failed: {e}, falling back to Spaces")
        
        # Fallback to Simple Spaces
        result = simple_spaces_client.remove_bg(img_png)
        provider_used = "spaces"
        model_or_space = "not-lain/background-removal"
        logger.info(f"remove_bg completed with Spaces: {model_or_space}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}

def do_upscale(img_png: bytes, scale: int) -> tuple[bytes, dict]:
    """Image upscaling with provider fallback"""
    provider_used = None
    model_or_space = None
    
    try:
        # Try DeepInfra first (skip for now, models not available)
        # model = os.getenv("DI_UPSCALE_MODEL", "xinntao/Real-ESRGAN")
        raise ProviderError(503, "DeepInfra upscale models temporarily unavailable")
        
    except ProviderError as e:
        logger.warning(f"DeepInfra upscale failed: {e}, falling back to Spaces")
        
        # Fallback to Simple Spaces
        result = simple_spaces_client.enhance(img_png, scale)
        provider_used = "spaces"
        model_or_space = "doevent/Face-Real-ESRGAN"
        logger.info(f"upscale completed with Spaces: {model_or_space}")
        return result, {"provider_used": provider_used, "model_or_space": model_or_space}
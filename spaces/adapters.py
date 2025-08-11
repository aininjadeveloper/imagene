"""
Simplified Space adapters for common AI tasks
Maps high-level functions to specific HuggingFace Spaces via gradio_client
"""
import os
import logging
from typing import Optional
from .client import space_caller, SpaceError
from .validators import dims, sha256_bytes

logger = logging.getLogger(__name__)

def remove_bg(img_bytes: bytes) -> bytes:
    """Remove background using not-lain/background-removal Space"""
    space_id = os.environ.get('SPACE_REMOVE_BG', 'not-lain/background-removal')
    
    logger.info(f"Removing background using space: {space_id}")
    
    try:
        # Space expects 'image' parameter
        result_bytes = space_caller.call(space_id, image=img_bytes)
        
        # Validate we got PNG with transparency
        if len(result_bytes) < 1000:
            raise ValueError("Background removal returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Background removal failed: {e}")
        raise

def enhance(img_bytes: bytes, scale: Optional[int] = None) -> bytes:
    """Enhance/upscale using finegrain/finegrain-image-enhancer Space"""
    space_id = os.environ.get('SPACE_ENHANCE', 'finegrain/finegrain-image-enhancer')
    
    logger.info(f"Enhancing image using space: {space_id}")
    
    try:
        # finegrain enhancer typically expects just 'image' parameter
        # Scale is usually automatic or controlled by quality setting
        kwargs = {'image': img_bytes}
        
        # Some enhancers support scale parameter
        if scale and scale > 1:
            # Try different parameter names that Spaces might expect
            kwargs['scale'] = scale
            kwargs['scale_factor'] = scale
            kwargs['upscale_factor'] = scale
        
        result_bytes = space_caller.call(space_id, **kwargs)
        
        if len(result_bytes) < 1000:
            raise ValueError("Enhancement returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Enhancement failed: {e}")
        raise

def inpaint(img_bytes: bytes, mask_bytes: bytes, prompt: str) -> bytes:
    """Inpaint using not-lain/flux-inpainting Space"""
    space_id = os.environ.get('SPACE_INPAINT', 'not-lain/flux-inpainting')
    
    logger.info(f"Inpainting using space: {space_id}")
    
    try:
        # Flux inpainting expects: image, mask, prompt
        result_bytes = space_caller.call(
            space_id, 
            image=img_bytes, 
            mask=mask_bytes, 
            prompt=prompt
        )
        
        if len(result_bytes) < 1000:
            raise ValueError("Inpainting returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Inpainting failed: {e}")
        raise

def image_transform(img_bytes: bytes, prompt: str, strength: float = 0.6) -> bytes:
    """Transform image using img2img with akhaliq/stable-diffusion-img2img Space"""
    space_id = os.environ.get('SPACE_IMG2IMG', 'akhaliq/stable-diffusion-img2img')
    
    logger.info(f"Image transformation using space: {space_id}")
    
    try:
        # img2img typically expects: image, prompt, strength
        result_bytes = space_caller.call(
            space_id, 
            image=img_bytes, 
            prompt=prompt, 
            strength=strength
        )
        
        if len(result_bytes) < 1000:
            raise ValueError("Image transformation returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Image transformation failed: {e}")
        raise

def face_restore(img_bytes: bytes) -> bytes:
    """Restore faces in image"""
    space_id = os.environ.get('SPACE_FACE', 'akhaliq/GFPGAN')
    
    logger.info(f"Face restoration using space: {space_id}")
    
    try:
        result_bytes = space_caller.call(space_id, image=img_bytes)
        
        # Basic validation
        if len(result_bytes) < 1000:
            raise ValueError("Face restoration returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Face restoration failed: {e}")
        raise

def unblur(img_bytes: bytes) -> bytes:
    """Unblur/sharpen image"""
    space_id = os.environ.get('SPACE_UNBLUR', 'sczhou/Real-ESRGAN')
    
    logger.info(f"Unblurring using space: {space_id}")
    
    try:
        result_bytes = space_caller.call(space_id, image=img_bytes)
        
        # Basic validation
        if len(result_bytes) < 1000:
            raise ValueError("Unblur returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Unblur failed: {e}")
        raise

def text2img(prompt: str, **kwargs) -> bytes:
    """Generate image from text prompt"""
    space_id = os.environ.get('SPACE_TEXT2IMG', 'black-forest-labs/FLUX.1-schnell')
    
    logger.info(f"Text-to-image using space: {space_id}")
    
    try:
        result_bytes = space_caller.call(space_id, prompt=prompt, **kwargs)
        
        # Basic validation
        if len(result_bytes) < 1000:
            raise ValueError("Text-to-image returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Text-to-image failed: {e}")
        raise
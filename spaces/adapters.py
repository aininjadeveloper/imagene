"""
Simplified Space adapters for common AI tasks
Maps high-level functions to specific HuggingFace Spaces
"""
import os
import logging
from .client import space_caller, SpaceError
from .validators import dims, sha256_bytes

logger = logging.getLogger(__name__)

def remove_bg(img_bytes: bytes) -> bytes:
    """Remove background from image using Spaces"""
    space_id = os.environ.get('SPACE_REMOVE_BG', 'schirrmacher/ormbg')
    
    logger.info(f"Removing background using space: {space_id}")
    
    try:
        result_bytes = space_caller.call(space_id, image=img_bytes)
        
        # Basic validation - ensure we got some output
        if len(result_bytes) < 1000:  # Less than 1KB is probably not a valid image
            raise ValueError("Background removal returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Background removal failed: {e}")
        raise

def enhance(img_bytes: bytes, mode: str = "auto", scale: int = 2) -> bytes:
    """Enhance/upscale image using Spaces"""
    space_id = os.environ.get('SPACE_ENHANCE', 'finegrain/finegrain-image-enhancer')
    
    logger.info(f"Enhancing image using space: {space_id} with scale: {scale}")
    
    try:
        # Some spaces expect different parameter names
        result_bytes = space_caller.call(space_id, image=img_bytes, scale=scale)
        
        # Basic validation
        if len(result_bytes) < 1000:
            raise ValueError("Enhancement returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Enhancement failed: {e}")
        raise

def inpaint(img_bytes: bytes, mask_bytes: bytes, prompt: str) -> bytes:
    """Inpaint image using mask and prompt"""
    space_id = os.environ.get('SPACE_INPAINT', 'Sanster/Lama-Cleaner')
    
    logger.info(f"Inpainting using space: {space_id}")
    
    try:
        result_bytes = space_caller.call(space_id, image=img_bytes, mask=mask_bytes, prompt=prompt)
        
        # Basic validation
        if len(result_bytes) < 1000:
            raise ValueError("Inpainting returned unusually small result")
        
        return result_bytes
        
    except Exception as e:
        logger.error(f"Inpainting failed: {e}")
        raise

def img2img(img_bytes: bytes, prompt: str, strength: float = 0.7) -> bytes:
    """Transform image using prompt"""
    space_id = os.environ.get('SPACE_IMG2IMG', 'stabilityai/stable-diffusion-xl-base-1.0')
    
    logger.info(f"Image transformation using space: {space_id}")
    
    try:
        result_bytes = space_caller.call(space_id, image=img_bytes, prompt=prompt, strength=strength)
        
        # Basic validation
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
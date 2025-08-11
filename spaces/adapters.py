"""
Simplified Space adapters for common AI tasks
Maps high-level functions to specific HuggingFace Spaces via direct API calls
"""
import os
import logging
from typing import Optional
from .hf_api_client import hf_api_client, HFAPIError
from .validators import dims, sha256_bytes

logger = logging.getLogger(__name__)

def remove_bg(img_bytes: bytes) -> bytes:
    """Remove background using HuggingFace API"""
    # Use a reliable background removal model
    model_id = os.environ.get('SPACE_REMOVE_BG', 'briaai/RMBG-1.4')
    
    logger.info(f"Removing background using model: {model_id}")
    
    try:
        # Call HF API directly
        result_bytes = hf_api_client.call_space_api(
            model_id, 
            files={'inputs': img_bytes}
        )
        
        # Validate we got a proper response
        if len(result_bytes) < 1000:
            raise ValueError("Background removal returned unusually small result")
        
        return result_bytes
        
    except HFAPIError as e:
        logger.error(f"Background removal failed: {e}")
        raise
    except Exception as e:
        logger.error(f"Background removal failed: {e}")
        raise

def enhance(img_bytes: bytes, scale: Optional[int] = None) -> bytes:
    """Enhance/upscale using HuggingFace API"""
    # Use Real-ESRGAN for upscaling
    model_id = os.environ.get('SPACE_ENHANCE', 'sberbank-ai/Real-ESRGAN')
    
    logger.info(f"Enhancing image using model: {model_id}")
    
    try:
        # Prepare data based on scale
        data = {}
        if scale and scale > 1:
            data['scale'] = str(scale)
        
        result_bytes = hf_api_client.call_space_api(
            model_id,
            files={'inputs': img_bytes},
            data=data
        )
        
        if len(result_bytes) < 1000:
            raise ValueError("Enhancement returned unusually small result")
        
        return result_bytes
        
    except HFAPIError as e:
        logger.error(f"Enhancement failed: {e}")
        raise
    except Exception as e:
        logger.error(f"Enhancement failed: {e}")
        raise

def inpaint(img_bytes: bytes, mask_bytes: bytes, prompt: str) -> bytes:
    """Inpaint using HuggingFace API"""
    # Use Stable Diffusion inpainting model
    model_id = os.environ.get('SPACE_INPAINT', 'runwayml/stable-diffusion-inpainting')
    
    logger.info(f"Inpainting using model: {model_id}")
    
    try:
        result_bytes = hf_api_client.call_space_api(
            model_id,
            files={
                'inputs': img_bytes,
                'mask': mask_bytes
            },
            data={'prompt': prompt}
        )
        
        if len(result_bytes) < 1000:
            raise ValueError("Inpainting returned unusually small result")
        
        return result_bytes
        
    except HFAPIError as e:
        logger.error(f"Inpainting failed: {e}")
        raise
    except Exception as e:
        logger.error(f"Inpainting failed: {e}")
        raise

def image_transform(img_bytes: bytes, prompt: str, strength: float = 0.6) -> bytes:
    """Transform image using HuggingFace API"""
    # Use Stable Diffusion img2img model
    model_id = os.environ.get('SPACE_IMG2IMG', 'runwayml/stable-diffusion-v1-5')
    
    logger.info(f"Image transformation using model: {model_id}")
    
    try:
        result_bytes = hf_api_client.call_space_api(
            model_id,
            files={'inputs': img_bytes},
            data={
                'prompt': prompt,
                'strength': str(strength)
            }
        )
        
        if len(result_bytes) < 1000:
            raise ValueError("Image transformation returned unusually small result")
        
        return result_bytes
        
    except HFAPIError as e:
        logger.error(f"Image transformation failed: {e}")
        raise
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
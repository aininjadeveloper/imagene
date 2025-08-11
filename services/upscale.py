"""
Image upscaling service for ImageGene
Uses HuggingFace endpoints for AI upscaling with validation
"""
import os
import logging
from services.fileio import to_b64, get_image_dimensions
from providers.hf_endpoint import hf_endpoint

logger = logging.getLogger(__name__)

def upscale(img_bytes: bytes, scale: int = 2) -> bytes:
    """Upscale image using HuggingFace Real-ESRGAN endpoint"""
    endpoint_url = os.environ.get("HF_UPSCALE_ENDPOINT") or os.environ.get("HF_REAL_ESRGAN_ENDPOINT")
    
    if not endpoint_url:
        raise ValueError("HF_UPSCALE_ENDPOINT not configured. Please set up upscaling endpoint.")
    
    if scale not in [2, 4]:
        raise ValueError("Scale must be 2 or 4")
    
    # Get original dimensions
    orig_w, orig_h = get_image_dimensions(img_bytes)
    logger.info(f"Original dimensions: {orig_w}x{orig_h}, target scale: {scale}x")
    
    try:
        # Convert to base64
        image_b64 = to_b64(img_bytes)
        
        # Try with requested scale first
        try:
            result_bytes = hf_endpoint.post_image(endpoint_url, image_b64, {"scale": scale})
            
            # Validate dimensions increased
            new_w, new_h = get_image_dimensions(result_bytes)
            
            if new_w <= orig_w or new_h <= orig_h:
                raise ValueError(f"Upscaling failed: output {new_w}x{new_h} not larger than input {orig_w}x{orig_h}")
            
            expected_w, expected_h = orig_w * scale, orig_h * scale
            if abs(new_w - expected_w) > 10 or abs(new_h - expected_h) > 10:
                logger.warning(f"Upscale dimensions {new_w}x{new_h} don't match expected {expected_w}x{expected_h}")
            
            logger.info(f"Upscaling successful: {orig_w}x{orig_h} → {new_w}x{new_h}")
            return result_bytes
            
        except Exception as e:
            if scale == 4:
                # Retry with 2x if 4x fails
                logger.warning(f"4x upscaling failed, retrying with 2x: {e}")
                result_bytes = hf_endpoint.post_image(endpoint_url, image_b64, {"scale": 2})
                
                new_w, new_h = get_image_dimensions(result_bytes)
                if new_w <= orig_w or new_h <= orig_h:
                    raise ValueError("Even 2x upscaling failed to increase dimensions")
                
                logger.info(f"Fallback 2x upscaling successful: {orig_w}x{orig_h} → {new_w}x{new_h}")
                return result_bytes
            else:
                raise
        
    except Exception as e:
        logger.error(f"Upscaling error: {e}")
        raise
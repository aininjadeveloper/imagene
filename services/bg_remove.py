"""
Background removal service for ImageGene
Uses HuggingFace endpoints for background removal with validation
"""
import os
import logging
from PIL import Image
from io import BytesIO
from providers.hf_endpoint import hf_endpoint
from services.fileio import to_b64

logger = logging.getLogger(__name__)

def remove_bg(img_bytes: bytes) -> bytes:
    """Remove background from image using HuggingFace endpoint"""
    endpoint_url = os.environ.get("HF_BG_ENDPOINT")
    
    if not endpoint_url:
        raise ValueError("HF_BG_ENDPOINT not configured. Please set up background removal endpoint.")
    
    try:
        # Convert to base64
        image_b64 = to_b64(img_bytes)
        
        # Call HuggingFace endpoint
        result_bytes = hf_endpoint.post_image(endpoint_url, image_b64)
        
        # Validate result has alpha channel and transparency
        if not _validate_transparency(result_bytes):
            raise ValueError("Background removal failed: no transparency detected in output")
        
        logger.info("Background removal successful with transparency validation")
        return result_bytes
        
    except Exception as e:
        logger.error(f"Background removal error: {e}")
        raise

def _validate_transparency(img_bytes: bytes) -> bool:
    """Validate that image has alpha channel with actual transparency"""
    try:
        with Image.open(BytesIO(img_bytes)) as img:
            # Check if image has alpha channel
            if img.mode not in ('RGBA', 'LA'):
                logger.warning("Output image has no alpha channel")
                return False
            
            # Check if at least 1% of pixels have alpha < 250 (transparent)
            if img.mode == 'RGBA':
                alpha_channel = img.split()[-1]  # Get alpha channel
                alpha_array = list(alpha_channel.getdata())
                
                transparent_pixels = sum(1 for alpha in alpha_array if alpha < 250)
                total_pixels = len(alpha_array)
                transparency_ratio = transparent_pixels / total_pixels
                
                if transparency_ratio < 0.01:  # Less than 1% transparent
                    logger.warning(f"Insufficient transparency: {transparency_ratio:.2%}")
                    return False
                
                logger.info(f"Transparency validation passed: {transparency_ratio:.2%} transparent pixels")
                return True
            
            return True  # LA mode assumed valid
            
    except Exception as e:
        logger.error(f"Transparency validation error: {e}")
        return False
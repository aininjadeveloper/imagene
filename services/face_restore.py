"""
Face restoration service for ImageGene
Uses HuggingFace endpoints for face enhancement
"""
import os
import logging
from typing import Tuple
from services.fileio import to_b64, get_image_hash
from providers.hf_endpoint import hf_endpoint

logger = logging.getLogger(__name__)

def face_restore(img_bytes: bytes) -> Tuple[bytes, str]:
    """Restore faces in image using HuggingFace GFPGAN endpoint"""
    endpoint_url = os.environ.get("HF_FACE_ENDPOINT") or os.environ.get("HF_GFPGAN_ENDPOINT")
    
    if not endpoint_url:
        raise ValueError("HF_FACE_ENDPOINT not configured. Please set up face restoration endpoint.")
    
    # Get original hash for comparison
    original_hash = get_image_hash(img_bytes)
    
    try:
        # Convert to base64
        image_b64 = to_b64(img_bytes)
        
        # Call HuggingFace endpoint
        result_bytes = hf_endpoint.post_image(endpoint_url, image_b64)
        
        # Check if image actually changed
        result_hash = get_image_hash(result_bytes)
        
        if original_hash == result_hash:
            logger.info("Face restoration: no faces detected or no changes made")
            return result_bytes, "No faces detected in the image"
        
        logger.info("Face restoration successful: faces enhanced")
        return result_bytes, "Faces successfully enhanced"
        
    except Exception as e:
        logger.error(f"Face restoration error: {e}")
        raise
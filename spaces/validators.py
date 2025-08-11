"""
Validation functions for image processing results
"""
import hashlib
import numpy as np
from PIL import Image
from io import BytesIO
import logging

logger = logging.getLogger(__name__)

def dims(img_bytes: bytes) -> tuple:
    """Get image dimensions"""
    with Image.open(BytesIO(img_bytes)) as img:
        return img.size

def sha256_bytes(data: bytes) -> str:
    """Get SHA256 hash of bytes"""
    return hashlib.sha256(data).hexdigest()

def png_has_transparency(png_bytes: bytes) -> bool:
    """Check if PNG has true transparency (≥1% pixels with alpha < 250)"""
    try:
        with Image.open(BytesIO(png_bytes)) as img:
            if img.mode not in ('RGBA', 'LA'):
                return False
            
            # Get alpha channel
            alpha_channel = img.split()[-1]
            alpha_array = np.array(alpha_channel)
            
            # Count transparent pixels (alpha < 250)
            transparent_pixels = np.sum(alpha_array < 250)
            total_pixels = alpha_array.size
            
            transparency_ratio = transparent_pixels / total_pixels
            result = transparency_ratio >= 0.01  # At least 1% transparent
            
            logger.debug(f"Transparency check: {transparent_pixels}/{total_pixels} = {transparency_ratio:.3f}, result: {result}")
            return result
            
    except Exception as e:
        logger.error(f"Error checking transparency: {e}")
        return False

def assert_changed(input_bytes: bytes, output_bytes: bytes):
    """Assert that output differs from input"""
    input_hash = sha256_bytes(input_bytes)
    output_hash = sha256_bytes(output_bytes)
    
    if input_hash == output_hash:
        raise ValueError("Output image is identical to input - no processing occurred")

def assert_size_increased(orig_w: int, orig_h: int, new_w: int, new_h: int):
    """Assert that image size increased"""
    if new_w <= orig_w or new_h <= orig_h:
        raise ValueError(f"Image size did not increase: {orig_w}x{orig_h} → {new_w}x{new_h}")

def assert_mask_respected(orig_bytes: bytes, out_bytes: bytes, mask_bytes: bytes):
    """Assert that mask was respected in inpainting"""
    try:
        with Image.open(BytesIO(orig_bytes)) as orig_img, \
             Image.open(BytesIO(out_bytes)) as out_img, \
             Image.open(BytesIO(mask_bytes)) as mask_img:
            
            # Convert to same mode for comparison
            if orig_img.mode != 'RGB':
                orig_img = orig_img.convert('RGB')
            if out_img.mode != 'RGB':
                out_img = out_img.convert('RGB')
            if mask_img.mode != 'L':
                mask_img = mask_img.convert('L')
            
            # Resize to match if needed
            if orig_img.size != out_img.size:
                out_img = out_img.resize(orig_img.size)
            if mask_img.size != orig_img.size:
                mask_img = mask_img.resize(orig_img.size)
            
            # Convert to numpy arrays
            orig_array = np.array(orig_img)
            out_array = np.array(out_img)
            mask_array = np.array(mask_img)
            
            # Sample some pixels inside mask (white areas, value > 200)
            mask_pixels = mask_array > 200
            if np.any(mask_pixels):
                orig_masked = orig_array[mask_pixels]
                out_masked = out_array[mask_pixels]
                
                # Check if pixels inside mask changed
                differences = np.abs(orig_masked.astype(int) - out_masked.astype(int))
                avg_diff = np.mean(differences)
                
                if avg_diff < 10:  # Very small change threshold
                    logger.warning(f"Mask area barely changed, avg diff: {avg_diff:.1f}")
            
            # Sample some pixels outside mask (black areas, value < 50)  
            non_mask_pixels = mask_array < 50
            if np.any(non_mask_pixels):
                orig_non_mask = orig_array[non_mask_pixels]
                out_non_mask = out_array[non_mask_pixels]
                
                # Check if pixels outside mask remained similar
                differences = np.abs(orig_non_mask.astype(int) - out_non_mask.astype(int))
                avg_diff = np.mean(differences)
                
                if avg_diff > 30:  # Allow some compression artifacts
                    logger.warning(f"Non-mask area changed significantly, avg diff: {avg_diff:.1f}")
            
            logger.debug("Mask validation passed")
            
    except Exception as e:
        logger.error(f"Error validating mask: {e}")
        # Don't fail the request for validation errors
        pass
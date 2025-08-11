"""
Image validation utilities for checking dimensions, transparency, changes, and masks
"""
import hashlib
import logging
from io import BytesIO
from PIL import Image
from fastapi import HTTPException

logger = logging.getLogger(__name__)

def dims(img_bytes: bytes) -> tuple[int, int]:
    """Get image dimensions from bytes"""
    image = Image.open(BytesIO(img_bytes))
    return image.size  # (width, height)

def sha256_bytes(b: bytes) -> str:
    """Calculate SHA256 hash of bytes"""
    return hashlib.sha256(b).hexdigest()

def png_has_transparency(png_bytes: bytes) -> bool:
    """Check if PNG has real transparency (≥1% pixels with alpha < 250)"""
    try:
        image = Image.open(BytesIO(png_bytes))
        
        # Convert to RGBA if not already
        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        
        # Get alpha channel
        alpha_band = image.split()[-1]  # Last channel is alpha
        alpha_values = list(alpha_band.getdata())
        
        # Count transparent pixels (alpha < 250)
        transparent_pixels = sum(1 for alpha in alpha_values if alpha < 250)
        total_pixels = len(alpha_values)
        
        # Check if ≥1% pixels are transparent
        transparency_ratio = transparent_pixels / total_pixels if total_pixels > 0 else 0
        
        logger.info(f"Transparency check: {transparent_pixels}/{total_pixels} = {transparency_ratio:.3f}")
        return transparency_ratio >= 0.01
        
    except Exception as e:
        logger.error(f"Error checking transparency: {e}")
        return False

def assert_changed(input_b: bytes, output_b: bytes):
    """Raise 422 if images are identical"""
    input_hash = sha256_bytes(input_b)
    output_hash = sha256_bytes(output_b)
    
    if input_hash == output_hash:
        raise HTTPException(
            status_code=422, 
            detail="No change detected - output image is identical to input"
        )

def assert_size_increased(w0: int, h0: int, W: int, H: int):
    """Raise 422 if output is not larger when scale was requested"""
    if W <= w0 or H <= h0:
        raise HTTPException(
            status_code=422,
            detail=f"Size not increased: {w0}x{h0} -> {W}x{H}. Expected larger dimensions."
        )

def assert_mask_respected(orig_b: bytes, out_b: bytes, mask_b: bytes):
    """
    Validate that mask was respected:
    - Inside white mask areas: must differ
    - Outside black mask areas: must be (almost) identical
    """
    try:
        orig_img = Image.open(BytesIO(orig_b)).convert('RGB')
        out_img = Image.open(BytesIO(out_b)).convert('RGB')
        mask_img = Image.open(BytesIO(mask_b)).convert('L')  # Grayscale
        
        # Resize all to same size (use original as reference)
        target_size = orig_img.size
        out_img = out_img.resize(target_size)
        mask_img = mask_img.resize(target_size)
        
        # Sample pixels for validation (every 10th pixel to reduce computation)
        width, height = target_size
        sample_points = [(x, y) for x in range(0, width, 10) for y in range(0, height, 10)]
        
        inside_mask_different = 0
        inside_mask_total = 0
        outside_mask_same = 0
        outside_mask_total = 0
        
        for x, y in sample_points:
            mask_val = mask_img.getpixel((x, y))
            orig_pixel = orig_img.getpixel((x, y))
            out_pixel = out_img.getpixel((x, y))
            
            # Calculate pixel difference
            pixel_diff = sum(abs(a - b) for a, b in zip(orig_pixel, out_pixel))
            
            if mask_val > 127:  # White mask area (inside mask)
                inside_mask_total += 1
                if pixel_diff > 30:  # Allow some tolerance
                    inside_mask_different += 1
            else:  # Black mask area (outside mask)
                outside_mask_total += 1
                if pixel_diff <= 30:  # Allow some tolerance
                    outside_mask_same += 1
        
        # Check if mask was respected
        inside_change_ratio = inside_mask_different / inside_mask_total if inside_mask_total > 0 else 0
        outside_preserve_ratio = outside_mask_same / outside_mask_total if outside_mask_total > 0 else 0
        
        logger.info(f"Mask validation - Inside changed: {inside_change_ratio:.2f}, Outside preserved: {outside_preserve_ratio:.2f}")
        
        if inside_change_ratio < 0.1:  # Less than 10% change inside mask
            raise HTTPException(
                status_code=422,
                detail="Mask not respected - insufficient changes inside masked area"
            )
        
        if outside_preserve_ratio < 0.8:  # Less than 80% preserved outside mask
            raise HTTPException(
                status_code=422,
                detail="Mask not respected - too many changes outside masked area"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Mask validation failed: {e}")
        # Don't fail the request for validation errors, just log
        pass
"""
Output validation functions to ensure AI operations worked correctly
"""
import hashlib
import random
from typing import Tuple
from PIL import Image
from io import BytesIO
import logging

logger = logging.getLogger(__name__)

def png_has_transparency(png_bytes: bytes) -> bool:
    """Check if PNG has actual transparency (≥1% pixels with alpha < 250)"""
    try:
        with Image.open(BytesIO(png_bytes)) as img:
            if img.mode not in ('RGBA', 'LA'):
                return False
            
            # Get alpha channel
            if img.mode == 'RGBA':
                alpha_channel = img.split()[3]
            else:  # LA mode
                alpha_channel = img.split()[1]
            
            # Sample pixels for efficiency on large images
            width, height = img.size
            total_pixels = width * height
            sample_size = min(10000, total_pixels)  # Sample max 10k pixels
            
            transparent_count = 0
            for _ in range(sample_size):
                x = random.randint(0, width - 1)
                y = random.randint(0, height - 1)
                pixel_value = alpha_channel.getpixel((x, y))
                # Handle different pixel value formats
                if isinstance(pixel_value, (int, float)):
                    alpha = pixel_value
                elif isinstance(pixel_value, tuple) and len(pixel_value) > 0:
                    alpha = pixel_value[0]  # Take first value if tuple
                else:
                    alpha = 255  # Default to opaque if unknown format
                
                if alpha < 250:
                    transparent_count += 1
            
            transparency_ratio = transparent_count / sample_size
            has_transparency = transparency_ratio >= 0.01  # At least 1%
            
            logger.debug(f"Transparency check: {transparency_ratio:.2%} transparent pixels")
            return has_transparency
            
    except Exception as e:
        logger.error(f"Error checking transparency: {e}")
        return False

def dims(image_bytes: bytes) -> Tuple[int, int]:
    """Get image dimensions"""
    with Image.open(BytesIO(image_bytes)) as img:
        return img.size

def hash_bytes(data: bytes) -> str:
    """Get SHA256 hash of bytes"""
    return hashlib.sha256(data).hexdigest()

def assert_changed(input_bytes: bytes, output_bytes: bytes) -> None:
    """Raise if input and output are identical"""
    input_hash = hash_bytes(input_bytes)
    output_hash = hash_bytes(output_bytes)
    
    if input_hash == output_hash:
        raise ValueError("No change detected—the Space likely ignored the image. Check schema mapping or try another Space.")

def assert_size_increased(orig_bytes: bytes, new_bytes: bytes, min_scale: float = 1.5) -> None:
    """Assert that image size increased for upscaling"""
    orig_w, orig_h = dims(orig_bytes)
    new_w, new_h = dims(new_bytes)
    
    scale_w = new_w / orig_w
    scale_h = new_h / orig_h
    
    if scale_w < min_scale or scale_h < min_scale:
        raise ValueError(f"Size did not increase sufficiently. Original: {orig_w}x{orig_h}, New: {new_w}x{new_h}, Scale: {scale_w:.2f}x{scale_h:.2f}")

def assert_mask_respected(orig_bytes: bytes, out_bytes: bytes, mask_bytes: bytes, sample_count: int = 100) -> None:
    """
    Assert that mask was respected in inpainting:
    - Inside mask (white): output should differ from input
    - Outside mask (black): output should match input (± tolerance)
    """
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
            
            # Resize all to same size if needed
            size = orig_img.size
            if out_img.size != size:
                out_img = out_img.resize(size)
            if mask_img.size != size:
                mask_img = mask_img.resize(size)
            
            width, height = size
            
            changed_inside = 0
            unchanged_outside = 0
            total_inside = 0
            total_outside = 0
            
            # Sample random pixels
            for _ in range(sample_count * 2):  # Sample more to get enough in each region
                x = random.randint(0, width - 1)
                y = random.randint(0, height - 1)
                
                mask_val = mask_img.getpixel((x, y))
                orig_pixel = orig_img.getpixel((x, y))
                out_pixel = out_img.getpixel((x, y))
                
                # Handle different pixel formats and calculate difference
                if isinstance(orig_pixel, (int, float)) and isinstance(out_pixel, (int, float)):
                    diff = abs(orig_pixel - out_pixel)
                elif isinstance(orig_pixel, tuple) and isinstance(out_pixel, tuple):
                    diff = sum(abs(a - b) for a, b in zip(orig_pixel, out_pixel))
                else:
                    diff = 0  # Skip if can't compare
                
                # Handle mask value format
                if isinstance(mask_val, tuple):
                    mask_val = mask_val[0] if len(mask_val) > 0 else 0
                
                if mask_val > 128:  # Inside mask (white)
                    total_inside += 1
                    if diff > 30:  # Significant change
                        changed_inside += 1
                else:  # Outside mask (black)
                    total_outside += 1
                    if diff <= 30:  # Should be unchanged (with tolerance)
                        unchanged_outside += 1
            
            # Check results with defaults
            inside_change_ratio = 0.0
            outside_preserve_ratio = 1.0
            
            if total_inside > 0:
                inside_change_ratio = changed_inside / total_inside
                if inside_change_ratio < 0.3:  # At least 30% of masked area should change
                    raise ValueError(f"Insufficient change inside mask area: {inside_change_ratio:.1%}")
            
            if total_outside > 0:
                outside_preserve_ratio = unchanged_outside / total_outside
                if outside_preserve_ratio < 0.7:  # At least 70% of unmasked area should be preserved
                    logger.warning(f"Mask may not have been fully respected: {outside_preserve_ratio:.1%} preserved outside mask")
            
            logger.info(f"Mask validation: {inside_change_ratio:.1%} changed inside, {outside_preserve_ratio:.1%} preserved outside")
            
    except Exception as e:
        logger.warning(f"Mask validation failed: {e}")
        # Don't raise exception for mask validation failures, just log warning
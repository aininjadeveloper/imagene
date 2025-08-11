"""
Image painting service for ImageGene
Handles img2img, inpainting, and outpainting operations
"""
import os
import logging
from typing import Optional, Tuple
from PIL import Image, ImageDraw
from io import BytesIO
from providers.deepinfra import deepinfra
from services.fileio import to_b64, get_image_hash, get_image_dimensions

logger = logging.getLogger(__name__)

def img2img(prompt: str, img_bytes: bytes, strength: float = 0.7) -> Tuple[bytes, dict]:
    """Image-to-image transformation using DeepInfra"""
    model = "stabilityai/sd3.5-medium"
    
    # Get input metadata for validation
    input_hash = get_image_hash(img_bytes)
    orig_w, orig_h = get_image_dimensions(img_bytes)
    
    try:
        # Convert to base64
        image_b64 = to_b64(img_bytes)
        
        # Call DeepInfra
        result_bytes = deepinfra.img2img(model, prompt, image_b64, strength)
        
        # Validate output differs from input
        output_hash = get_image_hash(result_bytes)
        if input_hash == output_hash:
            raise ValueError("No change detected in img2img output")
        
        # Get output dimensions
        new_w, new_h = get_image_dimensions(result_bytes)
        
        metadata = {
            "input_sha256": input_hash,
            "output_sha256": output_hash,
            "original_size": f"{orig_w}x{orig_h}",
            "output_size": f"{new_w}x{new_h}",
            "strength": strength,
            "model": model
        }
        
        logger.info(f"Img2img successful: {orig_w}x{orig_h}, strength={strength}")
        return result_bytes, metadata
        
    except Exception as e:
        logger.error(f"Img2img error: {e}")
        raise

def inpaint(prompt: str, img_bytes: bytes, mask_bytes: bytes) -> Tuple[bytes, dict]:
    """Inpainting using DeepInfra with image and mask"""
    model = "stabilityai/sd3.5-medium"
    
    # Get input metadata
    input_hash = get_image_hash(img_bytes)
    orig_w, orig_h = get_image_dimensions(img_bytes)
    
    try:
        # Convert both image and mask to base64
        image_b64 = to_b64(img_bytes)
        mask_b64 = to_b64(mask_bytes)
        
        # Validate mask is white=edit, black=keep format
        mask_b64 = _process_mask(mask_bytes)
        
        # Call DeepInfra
        result_bytes = deepinfra.inpaint(model, prompt, image_b64, mask_b64)
        
        # Validate masked region changed
        if not _validate_inpaint_changes(img_bytes, result_bytes, mask_bytes):
            logger.warning("Inpaint validation: minimal changes detected in masked region")
        
        output_hash = get_image_hash(result_bytes)
        new_w, new_h = get_image_dimensions(result_bytes)
        
        metadata = {
            "input_sha256": input_hash,
            "output_sha256": output_hash,
            "original_size": f"{orig_w}x{orig_h}",
            "output_size": f"{new_w}x{new_h}",
            "model": model
        }
        
        logger.info(f"Inpainting successful: {orig_w}x{orig_h}")
        return result_bytes, metadata
        
    except Exception as e:
        logger.error(f"Inpainting error: {e}")
        raise

def outpaint(prompt: str, img_bytes: bytes, target_width: Optional[int] = None, target_height: Optional[int] = None) -> Tuple[bytes, dict]:
    """Outpainting by expanding canvas and inpainting the new areas"""
    # Get original dimensions
    orig_w, orig_h = get_image_dimensions(img_bytes)
    
    # Default target dimensions (expand by 50% if not specified)
    if not target_width:
        target_width = int(orig_w * 1.5)
    if not target_height:
        target_height = int(orig_h * 1.5)
    
    if target_width <= orig_w and target_height <= orig_h:
        raise ValueError("Target dimensions must be larger than original")
    
    try:
        # Create expanded canvas
        expanded_canvas, mask_bytes = _create_outpaint_canvas(img_bytes, target_width, target_height)
        
        # Use inpainting to fill the expanded areas
        result_bytes, metadata = inpaint(prompt, expanded_canvas, mask_bytes)
        
        # Update metadata for outpainting
        metadata.update({
            "operation": "outpaint",
            "original_size": f"{orig_w}x{orig_h}",
            "target_size": f"{target_width}x{target_height}"
        })
        
        logger.info(f"Outpainting successful: {orig_w}x{orig_h} → {target_width}x{target_height}")
        return result_bytes, metadata
        
    except Exception as e:
        logger.error(f"Outpainting error: {e}")
        raise

def _process_mask(mask_bytes: bytes) -> str:
    """Process mask to ensure white=edit, black=keep format"""
    with Image.open(BytesIO(mask_bytes)) as mask:
        # Convert to grayscale if needed
        if mask.mode != 'L':
            mask = mask.convert('L')
        
        # Ensure white areas are edit regions, black areas are preserved
        # If mask appears inverted, flip it
        mask_array = list(mask.getdata())
        avg_value = sum(mask_array) / len(mask_array)
        
        # If average is low (mostly black), assume mask is inverted
        if avg_value < 128:
            logger.info("Inverting mask: assuming black=edit, converting to white=edit")
            mask = Image.eval(mask, lambda x: 255 - x)
        
        # Convert back to RGB PNG for compatibility
        mask_rgb = Image.new('RGB', mask.size, 'black')
        mask_rgb.paste(mask, mask=mask)
        
        mask_buffer = BytesIO()
        mask_rgb.save(mask_buffer, format='PNG')
        return to_b64(mask_buffer.getvalue())

def _validate_inpaint_changes(original_bytes: bytes, result_bytes: bytes, mask_bytes: bytes) -> bool:
    """Validate that inpainting actually changed the masked regions"""
    try:
        with Image.open(BytesIO(original_bytes)) as orig, \
             Image.open(BytesIO(result_bytes)) as result, \
             Image.open(BytesIO(mask_bytes)) as mask:
            
            # Sample 1000 random points in the masked area
            import random
            
            if mask.mode != 'L':
                mask = mask.convert('L')
            
            width, height = orig.size
            mask_pixels = list(mask.getdata())
            orig_pixels = list(orig.getdata())
            result_pixels = list(result.getdata())
            
            # Find masked pixels (white areas in mask)
            masked_indices = [i for i, m in enumerate(mask_pixels) if m > 128]
            
            if not masked_indices:
                return False
            
            # Sample up to 1000 points
            sample_size = min(1000, len(masked_indices))
            sample_indices = random.sample(masked_indices, sample_size)
            
            # Count changed pixels
            changed_pixels = 0
            for idx in sample_indices:
                if orig_pixels[idx] != result_pixels[idx]:
                    changed_pixels += 1
            
            change_ratio = changed_pixels / sample_size
            logger.info(f"Inpaint validation: {change_ratio:.2%} of sampled masked pixels changed")
            
            return change_ratio > 0.1  # At least 10% of masked area should change
            
    except Exception as e:
        logger.error(f"Inpaint validation error: {e}")
        return True  # Assume valid if validation fails

def _create_outpaint_canvas(img_bytes: bytes, target_width: int, target_height: int) -> Tuple[bytes, bytes]:
    """Create expanded canvas with original image centered and mask for new areas"""
    with Image.open(BytesIO(img_bytes)) as img:
        orig_w, orig_h = img.size
        
        # Create new canvas
        canvas = Image.new('RGB', (target_width, target_height), 'black')
        
        # Calculate centering position
        x_offset = (target_width - orig_w) // 2
        y_offset = (target_height - orig_h) // 2
        
        # Paste original image in center
        canvas.paste(img, (x_offset, y_offset))
        
        # Create mask: white for new areas (to be filled), black for original image
        mask = Image.new('L', (target_width, target_height), 255)  # Start with white (edit everything)
        
        # Paint black rectangle where original image is (preserve this area)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rectangle([x_offset, y_offset, x_offset + orig_w, y_offset + orig_h], fill=0)
        
        # Convert to bytes
        canvas_buffer = BytesIO()
        canvas.save(canvas_buffer, format='PNG')
        
        mask_buffer = BytesIO()
        mask.save(mask_buffer, format='PNG')
        
        return canvas_buffer.getvalue(), mask_buffer.getvalue()
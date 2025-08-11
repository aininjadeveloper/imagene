"""
Task adapters for HuggingFace Spaces
Maps ImageGene tasks to specific Space implementations
"""
import os
import logging
import time
from typing import Optional
from .client import space_caller
from .validators import (
    png_has_transparency, assert_changed, assert_size_increased,
    assert_mask_respected, dims, sha256_bytes
)

logger = logging.getLogger(__name__)

def remove_bg(image_bytes: bytes) -> bytes:
    """Remove background using not-lain/background-removal"""
    space_id = os.environ.get('SPACE_REMOVE_BG', 'not-lain/background-removal')
    
    start_time = time.time()
    logger.info(f"Starting background removal with space: {space_id}")
    
    # Get input metadata
    input_hash = sha256_bytes(image_bytes)
    orig_w, orig_h = dims(image_bytes)
    
    # Call the space
    result_bytes = space_caller.call(space_id, image=image_bytes)
    
    # Validate output
    output_hash = sha256_bytes(result_bytes)
    new_w, new_h = dims(result_bytes)
    
    # Ensure the image changed
    assert_changed(image_bytes, result_bytes)
    
    # Validate transparency
    if not png_has_transparency(result_bytes):
        raise ValueError("Space returned opaque image - background removal failed")
    
    duration = time.time() - start_time
    logger.info(f"Background removal completed in {duration:.2f}s, transparency: True")
    
    return result_bytes

def inpaint(image_bytes: bytes, mask_bytes: bytes, prompt: str) -> bytes:
    """Inpaint using not-lain/flux-inpainting"""
    space_id = os.environ.get('SPACE_INPAINT', 'not-lain/flux-inpainting')
    
    start_time = time.time()
    logger.info(f"Starting inpainting with space: {space_id}")
    
    # Get input metadata
    input_hash = sha256_bytes(image_bytes)
    orig_w, orig_h = dims(image_bytes)
    
    # Call the space
    result_bytes = space_caller.call(
        space_id, 
        image=image_bytes, 
        mask=mask_bytes, 
        prompt=prompt
    )
    
    # Validate output
    output_hash = sha256_bytes(result_bytes)
    new_w, new_h = dims(result_bytes)
    
    # Ensure the image changed
    assert_changed(image_bytes, result_bytes)
    
    # Validate mask was respected
    assert_mask_respected(image_bytes, result_bytes, mask_bytes)
    
    duration = time.time() - start_time
    logger.info(f"Inpainting completed in {duration:.2f}s")
    
    return result_bytes

def enhance(image_bytes: bytes, mode: str = "auto", scale: Optional[int] = None) -> bytes:
    """Enhance/upscale using finegrain/finegrain-image-enhancer"""
    space_id = os.environ.get('SPACE_ENHANCE', 'finegrain/finegrain-image-enhancer')
    
    start_time = time.time()
    logger.info(f"Starting enhancement with space: {space_id}, mode: {mode}, scale: {scale}")
    
    # Get input metadata
    input_hash = sha256_bytes(image_bytes)
    orig_w, orig_h = dims(image_bytes)
    
    # Prepare arguments based on what the space expects
    kwargs = {'image': image_bytes}
    
    if mode != "auto":
        kwargs['mode'] = mode
    
    if scale:
        # Try common parameter names for scale
        kwargs.update({
            'scale': scale,
            'scale_factor': scale,
            'upscale': scale,
            'upscale_factor': scale
        })
    
    # Call the space
    result_bytes = space_caller.call(space_id, **kwargs)
    
    # Validate output
    output_hash = sha256_bytes(result_bytes)
    new_w, new_h = dims(result_bytes)
    
    # Enhancement should either increase size OR improve quality (change hash)
    size_increased = new_w > orig_w or new_h > orig_h
    quality_improved = input_hash != output_hash
    
    if not size_increased and not quality_improved:
        raise ValueError("Enhancement failed - no size increase or quality improvement detected")
    
    # If scale was requested, validate it was honored (allow 10% variance)
    if scale and size_increased:
        expected_w = orig_w * scale
        expected_h = orig_h * scale
        
        scale_ok = (new_w >= expected_w * 0.9 and new_h >= expected_h * 0.9)
        if not scale_ok:
            logger.warning(f"Requested {scale}x scale but got {new_w/orig_w:.1f}x")
    
    duration = time.time() - start_time
    logger.info(f"Enhancement completed in {duration:.2f}s, size: {orig_w}x{orig_h} → {new_w}x{new_h}")
    
    return result_bytes

# Optional adapters for other tasks if UI calls them
def img2img(image_bytes: bytes, prompt: str, strength: float = 0.7) -> bytes:
    """Image-to-image using stable diffusion space"""
    space_id = os.environ.get('SPACE_IMG2IMG', 'akhaliq/stable-diffusion-img2img')
    
    start_time = time.time()
    logger.info(f"Starting img2img with space: {space_id}")
    
    result_bytes = space_caller.call(
        space_id,
        image=image_bytes,
        prompt=prompt,
        strength=strength
    )
    
    # Validate change
    assert_changed(image_bytes, result_bytes)
    
    duration = time.time() - start_time
    logger.info(f"Img2img completed in {duration:.2f}s")
    
    return result_bytes

def text2img(prompt: str, **kwargs) -> bytes:
    """Text-to-image generation"""
    space_id = os.environ.get('SPACE_TEXT2IMG', 'black-forest-labs/FLUX.1-schnell')
    
    start_time = time.time()
    logger.info(f"Starting text2img with space: {space_id}")
    
    result_bytes = space_caller.call(
        space_id,
        prompt=prompt,
        **kwargs
    )
    
    duration = time.time() - start_time
    logger.info(f"Text2img completed in {duration:.2f}s")
    
    return result_bytes

def unblur(image_bytes: bytes) -> bytes:
    """Unblur using Real-ESRGAN space"""
    space_id = os.environ.get('SPACE_UNBLUR', 'sczhou/Real-ESRGAN')
    
    start_time = time.time()
    logger.info(f"Starting unblur with space: {space_id}")
    
    result_bytes = space_caller.call(space_id, image=image_bytes)
    
    # Validate change
    assert_changed(image_bytes, result_bytes)
    
    duration = time.time() - start_time
    logger.info(f"Unblur completed in {duration:.2f}s")
    
    return result_bytes

def face_restore(image_bytes: bytes) -> bytes:
    """Face restoration using GFPGAN space"""
    space_id = os.environ.get('SPACE_FACE', 'akhaliq/GFPGAN')
    
    start_time = time.time()
    logger.info(f"Starting face restoration with space: {space_id}")
    
    result_bytes = space_caller.call(space_id, image=image_bytes)
    
    # Face restoration might not change the image if no faces are detected
    # So we don't assert_changed here
    
    duration = time.time() - start_time
    logger.info(f"Face restoration completed in {duration:.2f}s")
    
    return result_bytes
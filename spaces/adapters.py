"""
Task adapters for different AI operations using HuggingFace Spaces
Each function maps to a specific Space and handles input/output correctly
"""
import os
import logging
from typing import Optional, Dict, Any
from PIL import Image, ImageDraw
from io import BytesIO
from .client import SpaceCaller

logger = logging.getLogger(__name__)

def _get_space_env(key: str) -> str:
    """Get Space ID from environment with validation"""
    space_id = os.environ.get(key)
    if not space_id:
        raise ValueError(f"Environment variable {key} not set")
    return space_id

def _create_outpaint_mask(image_bytes: bytes, target_w: int, target_h: int) -> bytes:
    """Create outpainting mask: white where we want new content, black on original"""
    with Image.open(BytesIO(image_bytes)) as img:
        orig_w, orig_h = img.size
        
        # Create larger canvas
        mask = Image.new('L', (target_w, target_h), 255)  # White background
        
        # Calculate centering position
        x_offset = (target_w - orig_w) // 2
        y_offset = (target_h - orig_h) // 2
        
        # Paste black rectangle where original image goes
        draw = ImageDraw.Draw(mask)
        draw.rectangle([x_offset, y_offset, x_offset + orig_w, y_offset + orig_h], fill=0)
        
        # Convert to bytes
        buffer = BytesIO()
        mask.save(buffer, format='PNG')
        return buffer.getvalue()

def text2img(prompt: str, width: int = 512, height: int = 512, style: Optional[str] = None) -> bytes:
    """Generate image from text using configured Space"""
    space_id = _get_space_env('SPACE_TEXT2IMG')
    caller = SpaceCaller(space_id)
    
    try:
        # For FLUX.1-schnell Space, use positional arguments only
        if "FLUX" in space_id or "flux" in space_id.lower():
            # FLUX.1 expects prompt as first positional argument
            logger.info(f"Using FLUX.1 Space with prompt: {prompt[:50]}...")
            return caller.predict(prompt)
        else:
            # Try common parameter patterns for other text-to-image Spaces
            kwargs = {'prompt': prompt, 'width': width, 'height': height}
            if style:
                kwargs['style'] = style
                
            # Most text2img Spaces use index 0 or "generate" function
            try:
                return caller.predict(0, **kwargs)
            except Exception as e1:
                logger.warning(f"Failed with index 0: {e1}")
                try:
                    return caller.predict("generate", **kwargs)
                except Exception as e2:
                    logger.warning(f"Failed with 'generate': {e2}")
                    # Try without dimensions
                    return caller.predict(0, prompt=prompt)
                
    except Exception as e:
        raise RuntimeError(f"Text2img failed with Space {space_id}: {e}")

def img2img(image_bytes: bytes, prompt: str, strength: float = 0.6) -> bytes:
    """Transform image with prompt using img2img Space"""
    space_id = _get_space_env('SPACE_IMG2IMG')
    caller = SpaceCaller(space_id)
    
    # Validate strength
    strength = max(0.2, min(0.9, strength))
    
    try:
        # Common img2img patterns
        kwargs = {
            'image': image_bytes,
            'prompt': prompt,
            'strength': strength
        }
        
        try:
            return caller.predict(0, **kwargs)
        except Exception as e1:
            logger.warning(f"Failed with standard params: {e1}")
            # Try alternative parameter names
            kwargs_alt = {
                'init_image': image_bytes,
                'prompt': prompt,
                'denoising_strength': strength
            }
            return caller.predict(0, **kwargs_alt)
            
    except Exception as e:
        raise RuntimeError(f"Img2img failed with Space {space_id}: {e}")

def inpaint(image_bytes: bytes, mask_bytes: bytes, prompt: str) -> bytes:
    """Inpaint image using mask and prompt"""
    space_id = _get_space_env('SPACE_INPAINT')
    caller = SpaceCaller(space_id)
    
    try:
        kwargs = {
            'image': image_bytes,
            'mask': mask_bytes,
            'prompt': prompt
        }
        
        try:
            return caller.predict(0, **kwargs)
        except Exception as e1:
            logger.warning(f"Failed with standard params: {e1}")
            # Try alternative parameter names
            kwargs_alt = {
                'init_image': image_bytes,
                'mask_image': mask_bytes,
                'prompt': prompt
            }
            return caller.predict(0, **kwargs_alt)
            
    except Exception as e:
        raise RuntimeError(f"Inpaint failed with Space {space_id}: {e}")

def outpaint(image_bytes: bytes, prompt: str, target_w: int, target_h: Optional[int] = None) -> bytes:
    """Outpaint image to larger canvas"""
    if target_h is None:
        target_h = target_w
        
    # Create outpainting mask
    mask_bytes = _create_outpaint_mask(image_bytes, target_w, target_h)
    
    # Create larger canvas with original image centered
    with Image.open(BytesIO(image_bytes)) as img:
        orig_w, orig_h = img.size
        
        # Create new canvas
        canvas = Image.new('RGB', (target_w, target_h), (255, 255, 255))
        
        # Center original image
        x_offset = (target_w - orig_w) // 2
        y_offset = (target_h - orig_h) // 2
        canvas.paste(img, (x_offset, y_offset))
        
        # Convert canvas to bytes
        canvas_buffer = BytesIO()
        canvas.save(canvas_buffer, format='PNG')
        canvas_bytes = canvas_buffer.getvalue()
    
    # Use inpaint with the mask
    return inpaint(canvas_bytes, mask_bytes, prompt)

def remove_bg(image_bytes: bytes) -> bytes:
    """Remove background from image"""
    space_id = _get_space_env('SPACE_REMOVE_BG')
    caller = SpaceCaller(space_id)
    
    try:
        # Most BG removal Spaces just take an image
        return caller.predict(0, image=image_bytes)
        
    except Exception as e:
        raise RuntimeError(f"Remove BG failed with Space {space_id}: {e}")

def upscale(image_bytes: bytes, scale: int = 2) -> bytes:
    """Upscale image using AI"""
    space_id = _get_space_env('SPACE_UPSCALE')
    caller = SpaceCaller(space_id)
    
    # Validate scale
    if scale not in [2, 4]:
        scale = 2
    
    try:
        # Try with scale parameter
        try:
            return caller.predict(0, image=image_bytes, scale=scale)
        except Exception as e1:
            logger.warning(f"Failed with scale param: {e1}")
            # Try without scale parameter
            return caller.predict(0, image=image_bytes)
            
    except Exception as e:
        raise RuntimeError(f"Upscale failed with Space {space_id}: {e}")

def face_restore(image_bytes: bytes) -> bytes:
    """Restore faces in image"""
    space_id = _get_space_env('SPACE_FACE')
    caller = SpaceCaller(space_id)
    
    try:
        return caller.predict(0, image=image_bytes)
        
    except Exception as e:
        raise RuntimeError(f"Face restore failed with Space {space_id}: {e}")

def unblur(image_bytes: bytes) -> bytes:
    """Remove blur from image"""
    space_id = _get_space_env('SPACE_UNBLUR')
    caller = SpaceCaller(space_id)
    
    try:
        return caller.predict(0, image=image_bytes)
        
    except Exception as e:
        raise RuntimeError(f"Unblur failed with Space {space_id}: {e}")

def gen3d(prompt: Optional[str] = None, image_bytes: Optional[bytes] = None, mode: str = "text") -> bytes:
    """Generate 3D content"""
    space_id = _get_space_env('SPACE_3D')
    caller = SpaceCaller(space_id)
    
    try:
        if mode == "text" and prompt:
            return caller.predict(0, prompt=prompt)
        elif mode == "image" and image_bytes:
            return caller.predict(0, image=image_bytes)
        else:
            raise ValueError("Invalid mode or missing required parameters")
            
    except Exception as e:
        raise RuntimeError(f"3D generation failed with Space {space_id}: {e}")
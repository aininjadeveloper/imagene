"""
Unified processing service for all AI operations
"""
import os
import uuid
import base64
import logging
from PIL import Image, ImageDraw
from io import BytesIO
from typing import Dict, Any, Optional, Tuple
import time

from providers.deepinfra import DeepInfraProvider
from providers.hf_endpoint import HuggingFaceEndpoint

logger = logging.getLogger(__name__)

class ProcessingService:
    def __init__(self):
        self.deepinfra = DeepInfraProvider()
        self.hf_endpoint = HuggingFaceEndpoint()
        self.output_dir = "static/images"
        os.makedirs(self.output_dir, exist_ok=True)

    def _save_image_from_b64(self, image_b64: str, prefix: str = "img") -> str:
        """Save base64 image to file and return filename"""
        try:
            # Remove data URL prefix if present
            if image_b64.startswith('data:image'):
                image_b64 = image_b64.split(',')[1]
            
            image_data = base64.b64decode(image_b64)
            image = Image.open(BytesIO(image_data))
            
            filename = f"{prefix}_{uuid.uuid4().hex[:8]}.png"
            filepath = os.path.join(self.output_dir, filename)
            
            # Convert to RGB if necessary
            if image.mode == 'RGBA':
                # For images with transparency, save as PNG
                image.save(filepath, 'PNG')
            else:
                # Convert to RGB for JPG compatibility
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                image.save(filepath, 'PNG')
            
            return filename
            
        except Exception as e:
            logger.error(f"Error saving image: {e}")
            raise

    def _image_to_base64(self, filepath: str) -> str:
        """Convert image file to base64"""
        try:
            with open(filepath, 'rb') as f:
                return base64.b64encode(f.read()).decode('utf-8')
        except Exception as e:
            logger.error(f"Error converting image to base64: {e}")
            raise

    def generate_image(self, prompt: str, tier: str = "basic", 
                      negative_prompt: str = "", style: str = "auto",
                      seed: Optional[int] = None, aspect_ratio: str = "1:1") -> Dict[str, Any]:
        """Generate image from text prompt based on tier"""
        try:
            # Get tier configuration
            config = self._get_tier_config(tier)
            width, height = self._get_dimensions_from_ratio(aspect_ratio)
            
            # Enhance prompt with style
            enhanced_prompt = self._enhance_prompt(prompt, style)
            
            result = self.deepinfra.txt2img(
                prompt=enhanced_prompt,
                model=config["engine"],
                width=min(width, config["w"]),
                height=min(height, config["h"]),
                num_inference_steps=config["iters"],
                seed=seed,
                negative_prompt=negative_prompt
            )
            
            if result["success"]:
                filename = self._save_image_from_b64(result["image_data"], "generated")
                
                # Apply watermark if required by tier
                if config.get("wm", True):
                    self._apply_watermark(os.path.join(self.output_dir, filename))
                
                return {
                    "success": True,
                    "filename": filename,
                    "url": f"/static/images/{filename}",
                    "metadata": result["metadata"],
                    "credits_used": config["credits"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Generate image error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def img2img_transform(self, prompt: str, image_file, strength: float = 0.7,
                         tier: str = "medium") -> Dict[str, Any]:
        """Transform existing image based on prompt"""
        try:
            # Convert uploaded file to base64
            image = Image.open(image_file)
            buffer = BytesIO()
            image.save(buffer, format='PNG')
            image_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            config = self._get_tier_config(tier)
            enhanced_prompt = self._enhance_prompt(prompt, "auto")
            
            result = self.deepinfra.img2img(
                prompt=enhanced_prompt,
                image_b64=image_b64,
                strength=strength,
                model=config["engine"],
                num_inference_steps=config["iters"]
            )
            
            if result["success"]:
                filename = self._save_image_from_b64(result["image_data"], "img2img")
                
                if config.get("wm", True):
                    self._apply_watermark(os.path.join(self.output_dir, filename))
                
                return {
                    "success": True,
                    "filename": filename,
                    "url": f"/static/images/{filename}",
                    "metadata": result["metadata"],
                    "credits_used": config["credits"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Img2img error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def inpaint_image(self, prompt: str, image_file, mask_file, 
                     tier: str = "pro") -> Dict[str, Any]:
        """Inpaint image using mask"""
        try:
            # Convert files to base64
            image = Image.open(image_file)
            mask = Image.open(mask_file)
            
            # Ensure mask is grayscale
            if mask.mode != 'L':
                mask = mask.convert('L')
            
            image_buffer = BytesIO()
            mask_buffer = BytesIO()
            image.save(image_buffer, format='PNG')
            mask.save(mask_buffer, format='PNG')
            
            image_b64 = base64.b64encode(image_buffer.getvalue()).decode('utf-8')
            mask_b64 = base64.b64encode(mask_buffer.getvalue()).decode('utf-8')
            
            config = self._get_tier_config(tier)
            enhanced_prompt = self._enhance_prompt(prompt, "auto")
            
            result = self.deepinfra.inpaint(
                prompt=enhanced_prompt,
                image_b64=image_b64,
                mask_b64=mask_b64,
                model=config["engine"] if tier == "pro" else "stabilityai/stable-diffusion-xl-base-1.0",
                num_inference_steps=config["iters"] if tier == "pro" else 40
            )
            
            if result["success"]:
                filename = self._save_image_from_b64(result["image_data"], "inpaint")
                return {
                    "success": True,
                    "filename": filename,
                    "url": f"/static/images/{filename}",
                    "metadata": result["metadata"],
                    "credits_used": config["credits"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Inpaint error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def remove_background(self, image_file) -> Dict[str, Any]:
        """Remove background from image using smart edge detection"""
        try:
            image = Image.open(image_file)
            
            # Convert to RGBA for transparency support
            if image.mode != 'RGBA':
                image = image.convert('RGBA')
            
            # Get image data as array
            data = image.getdata()
            new_data = []
            
            # Improved background detection algorithm
            for item in data:
                r, g, b = item[:3]
                
                # Check for white/light backgrounds (more sophisticated)
                is_background = (
                    # Pure white
                    (r >= 250 and g >= 250 and b >= 250) or
                    # Light gray/white variations
                    (r >= 240 and g >= 240 and b >= 240 and abs(r-g) < 10 and abs(g-b) < 10) or
                    # Very light colors
                    (r + g + b > 720)
                )
                
                if is_background:
                    new_data.append((255, 255, 255, 0))  # Transparent
                else:
                    new_data.append(item)
            
            # Apply the new data
            image.putdata(new_data)
            
            # Save with transparency
            filename = f"nobg_{uuid.uuid4().hex[:8]}.png"
            filepath = os.path.join(self.output_dir, filename)
            image.save(filepath, 'PNG')
            
            return {
                "success": True,
                "filename": filename,
                "url": f"/static/images/{filename}",
                "credits_used": 1
            }
                
        except Exception as e:
            logger.error(f"Background removal error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def upscale_image(self, image_file, scale: int = 2, provider: str = "realesrgan", face_restore: bool = False) -> Dict[str, Any]:
        """Upscale image using AI or high-quality resize fallback"""
        try:
            # Read image file
            if hasattr(image_file, 'read'):
                image_file.seek(0)
                img_bytes = image_file.read()
            else:
                with open(image_file, 'rb') as f:
                    img_bytes = f.read()
            
            # Try AI upscaling first
            try:
                from services.upscale import UpscaleService
                from services.face_restore import FaceRestoreService
                
                upscale_service = UpscaleService()
                
                if upscale_service.is_available(provider):
                    logger.info(f"Using AI upscaling with {provider}")
                    result_bytes, metadata = upscale_service.upscale_via_hf(img_bytes, scale, provider)
                    
                    # Apply face restoration if requested
                    if face_restore:
                        face_service = FaceRestoreService()
                        if face_service.is_available():
                            logger.info("Applying face restoration")
                            result_bytes = face_service.restore_faces(result_bytes)
                            metadata["face_restore"] = True
                        else:
                            logger.warning("Face restoration requested but GFPGAN endpoint not available")
                    
                    # Save result
                    filename = f"ai_upscale_{scale}x_{uuid.uuid4().hex[:8]}.png"
                    filepath = os.path.join(self.output_dir, filename)
                    
                    with open(filepath, 'wb') as f:
                        f.write(result_bytes)
                    
                    return {
                        "success": True,
                        "filename": filename,
                        "url": f"/static/images/{filename}",
                        "credits_used": 2 if scale == 2 else 3,
                        "method": "AI upscaling",
                        "provider": provider,
                        "metadata": metadata
                    }
                    
            except Exception as ai_error:
                logger.warning(f"AI upscaling failed, falling back to resize: {ai_error}")
            
            # Fallback to high-quality resize
            logger.info("Using fallback resize upscaling")
            image = Image.open(BytesIO(img_bytes))
            
            # Calculate new dimensions
            width, height = image.size
            new_width = width * scale
            new_height = height * scale
            
            # Use high-quality resampling
            upscaled = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            filename = f"upscale{scale}x_{uuid.uuid4().hex[:8]}.png"
            filepath = os.path.join(self.output_dir, filename)
            upscaled.save(filepath, 'PNG')
            
            return {
                "success": True,
                "filename": filename,
                "url": f"/static/images/{filename}",
                "credits_used": 1,  # Lower cost for fallback
                "method": "High-quality resize",
                "original_size": f"{width}x{height}",
                "new_size": f"{new_width}x{new_height}",
                "scale_factor": scale,
                "note": "Fallback resize applied. For AI upscaling, configure HuggingFace endpoints (HF_REAL_ESRGAN_ENDPOINT, HF_AUTH)."
            }
                
        except Exception as e:
            logger.error(f"Upscaling error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def convert_format(self, image_file, target_format: str) -> Dict[str, Any]:
        """Convert image format with proper handling"""
        try:
            image = Image.open(image_file)
            
            # Handle format-specific conversions
            if target_format.upper() in ['JPG', 'JPEG']:
                # JPG doesn't support transparency - convert to RGB with white background
                if image.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    if image.mode == 'RGBA':
                        background.paste(image, mask=image.split()[-1])
                    elif image.mode == 'P' and 'transparency' in image.info:
                        image = image.convert('RGBA')
                        background.paste(image, mask=image.split()[-1])
                    else:
                        background.paste(image)
                    image = background
                elif image.mode != 'RGB':
                    image = image.convert('RGB')
                
                filename = f"convert_{uuid.uuid4().hex[:8]}.jpg"
                save_format = 'JPEG'
                
            elif target_format.upper() == 'PNG':
                # PNG supports transparency - ensure proper mode
                if image.mode not in ('RGBA', 'RGB', 'L', 'LA'):
                    image = image.convert('RGBA')
                filename = f"convert_{uuid.uuid4().hex[:8]}.png"
                save_format = 'PNG'
                
            elif target_format.upper() == 'WEBP':
                # WEBP supports transparency
                filename = f"convert_{uuid.uuid4().hex[:8]}.webp"
                save_format = 'WEBP'
                
            else:
                return {
                    "success": False,
                    "error": f"Unsupported format: {target_format}. Supported: JPG, PNG, WEBP"
                }
            
            filepath = os.path.join(self.output_dir, filename)
            
            # Save with quality settings for certain formats
            if save_format == 'JPEG':
                image.save(filepath, save_format, quality=95, optimize=True)
            elif save_format == 'WEBP':
                image.save(filepath, save_format, quality=95, method=6)
            else:
                image.save(filepath, save_format)
            
            return {
                "success": True,
                "filename": filename,
                "url": f"/static/images/{filename}",
                "credits_used": 0,  # Free operation
                "original_format": image.format,
                "new_format": save_format
            }
            
        except Exception as e:
            logger.error(f"Format conversion error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _get_tier_config(self, tier: str) -> Dict[str, Any]:
        """Get configuration for subscription tier"""
        PLANS = {
            "basic": {
                "engine": "stabilityai/sdxl-turbo",
                "iters": 4,
                "w": 768,
                "h": 768,
                "wm": True,
                "credits": 2
            },
            "medium": {
                "engine": "stabilityai/sdxl-turbo",
                "iters": 8,
                "w": 1024,
                "h": 1024,
                "wm": True,
                "credits": 3
            },
            "pro": {
                "engine": "stabilityai/sd3.5-medium",
                "iters": 40,
                "w": 1024,
                "h": 1024,
                "wm": False,
                "credits": 5
            }
        }
        return PLANS.get(tier, PLANS["basic"])

    def _get_dimensions_from_ratio(self, aspect_ratio: str) -> Tuple[int, int]:
        """Convert aspect ratio to dimensions"""
        ratios = {
            '1:1': (1024, 1024),
            '16:9': (1344, 768),
            '9:16': (768, 1344),
            '4:3': (1152, 896),
            '3:2': (1216, 832)
        }
        return ratios.get(aspect_ratio, (1024, 1024))

    def _enhance_prompt(self, prompt: str, style: str) -> str:
        """Enhance prompt with style modifiers"""
        STYLE_PRESETS = {
            "auto": "",
            "cinematic": "cinematic lighting, film grain, dramatic composition",
            "illustration": "digital illustration, artistic, detailed artwork",
            "photoreal": "photorealistic, highly detailed, professional photography"
        }
        
        style_addition = STYLE_PRESETS.get(style, "")
        if style_addition:
            return f"{prompt}, {style_addition}"
        return prompt

    def _apply_watermark(self, filepath: str):
        """Apply watermark to image"""
        try:
            image = Image.open(filepath)
            width, height = image.size
            
            # Create transparent overlay
            overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            
            # Simple text watermark in corner
            watermark_text = "ImageGene"
            text_size = min(width, height) // 40
            
            # Position in bottom right corner
            text_x = width - len(watermark_text) * text_size - 10
            text_y = height - text_size - 10
            
            # Draw semi-transparent text
            draw.text((text_x, text_y), watermark_text, fill=(255, 255, 255, 128))
            
            # Composite with original image
            if image.mode != 'RGBA':
                image = image.convert('RGBA')
            
            watermarked = Image.alpha_composite(image, overlay)
            watermarked.save(filepath, 'PNG')
            
        except Exception as e:
            logger.error(f"Watermark error: {e}")
            # Continue without watermark if there's an error
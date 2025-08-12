"""
Unified Image Provider for ImageGene
All AI image tools route through DeepInfra's OpenAI-compatible Images API
"""
import os
import base64
import logging
import requests
from io import BytesIO
from PIL import Image
from typing import Literal, Optional, Dict, Any, Tuple

logger = logging.getLogger(__name__)

class ImageProviderError(Exception):
    """Custom exception for image provider errors"""
    def __init__(self, code: str, message: str, hint: str = "", provider_response: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
        self.provider_response = provider_response[:200] if provider_response else ""

class ImageProvider:
    """Unified image provider using DeepInfra OpenAI-compatible API"""
    
    def __init__(self):
        self.token = os.getenv('DEEPINFRA_TOKEN')
        self.model_id = os.getenv('MODEL_ID', 'stabilityai/sdxl-turbo')
        
        if not self.token:
            raise ImageProviderError(
                "MISSING_TOKEN", 
                "DEEPINFRA_TOKEN not configured",
                "Add your DeepInfra API token to environment variables"
            )
        
        if not self.model_id:
            raise ImageProviderError(
                "MISSING_MODEL", 
                "MODEL_ID not configured",
                "Set MODEL_ID environment variable"
            )
        
        self.base_url = "https://api.deepinfra.com/v1/openai/images"
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "User-Agent": "ImageGene/1.0"
        }
        
        # Cache for edits support detection
        self._edits_supported = None
        
        logger.info(f"ImageProvider initialized with model {self.model_id}, token ending in {self.token[-6:]}")
    
    def _parse_size(self, size: Optional[str]) -> Tuple[int, int]:
        """Parse size string like '1024x1024' to width, height"""
        if not size:
            return 1024, 1024
        
        try:
            if 'x' in size.lower():
                w, h = size.lower().split('x')
                width, height = int(w), int(h)
            else:
                width = height = int(size)
            
            # Cap at 2048x2048
            width = min(max(width, 256), 2048)
            height = min(max(height, 256), 2048)
            
            return width, height
        except:
            return 1024, 1024
    
    def _validate_image_bytes(self, image_bytes: bytes) -> bytes:
        """Validate and limit image bytes (≤ 15MB)"""
        if len(image_bytes) > 15 * 1024 * 1024:  # 15MB
            raise ImageProviderError(
                "FILE_TOO_LARGE",
                "Image file too large (max 15MB)",
                "Reduce image file size or resolution"
            )
        
        try:
            # Verify it's a valid image
            img = Image.open(BytesIO(image_bytes))
            img.verify()
            return image_bytes
        except Exception as e:
            raise ImageProviderError(
                "INVALID_IMAGE",
                "Invalid image file format",
                "Use PNG, JPG, JPEG, or WebP format"
            )
    
    def _make_request(self, endpoint: str, **kwargs) -> requests.Response:
        """Make HTTP request with timeout and retry"""
        url = f"{self.base_url}/{endpoint}"
        
        # Set timeout
        kwargs.setdefault('timeout', 60)
        
        try:
            response = requests.post(url, **kwargs)
            return response
        except requests.exceptions.Timeout:
            raise ImageProviderError(
                "TIMEOUT",
                "Request timed out",
                "Try again with a simpler prompt or smaller image"
            )
        except requests.exceptions.RequestException as e:
            # Retry once on network error
            try:
                response = requests.post(url, **kwargs)
                return response
            except:
                raise ImageProviderError(
                    "NETWORK_ERROR",
                    f"Network error: {str(e)[:100]}",
                    "Check internet connection and try again"
                )
    
    def _handle_response(self, response: requests.Response, task: str) -> Dict[str, Any]:
        """Handle API response and extract result"""
        try:
            result = response.json()
        except:
            raise ImageProviderError(
                "INVALID_RESPONSE",
                "Invalid JSON response from provider",
                "Try again or contact support"
            )
        
        if response.status_code >= 400:
            error_msg = result.get('error', {}).get('message', str(result))
            
            if response.status_code == 400 and 'edits' in error_msg:
                raise ImageProviderError(
                    "EDITS_NOT_SUPPORTED",
                    f"This model doesn't support {task}",
                    "Try text2img instead or switch model"
                )
            
            raise ImageProviderError(
                f"HTTP_{response.status_code}",
                f"Provider error: {error_msg[:200]}",
                "Try again or adjust parameters",
                str(result)[:200]
            )
        
        return result
    
    def _text2img(self, prompt: str, size: str) -> bytes:
        """Generate image from text prompt"""
        width, height = self._parse_size(size)
        
        data = {
            "model": self.model_id,
            "prompt": prompt,
            "size": f"{width}x{height}",
            "n": 1
        }
        
        response = self._make_request("generations", 
                                    headers=self.headers, 
                                    json=data)
        
        result = self._handle_response(response, "text2img")
        
        if 'data' not in result or not result['data']:
            raise ImageProviderError(
                "NO_IMAGE_DATA",
                "No image generated",
                "Try a different prompt"
            )
        
        # Extract image URL or base64
        image_data = result['data'][0]
        if 'url' in image_data:
            # Download from URL
            img_response = requests.get(image_data['url'], timeout=30)
            return img_response.content
        elif 'b64_json' in image_data:
            # Decode base64
            return base64.b64decode(image_data['b64_json'])
        else:
            raise ImageProviderError(
                "NO_IMAGE_DATA",
                "No image data in response",
                "Try again"
            )
    
    def _transform(self, image_bytes: bytes, prompt: str, strength: float, size: str) -> Tuple[bytes, Dict[str, Any]]:
        """Transform image using img2img"""
        try:
            # Prepare multipart data
            files = {
                'image': ('image.png', BytesIO(image_bytes), 'image/png')
            }
            
            data = {
                'model': self.model_id,
                'prompt': prompt,
                'strength': str(strength),
                'size': size
            }
            
            response = self._make_request("edits",
                                        headers={k: v for k, v in self.headers.items() if k != 'Content-Type'},
                                        files=files,
                                        data=data)
            
            result = self._handle_response(response, "transform")
            self._edits_supported = True
            
            # Extract result
            if 'data' not in result or not result['data']:
                raise ImageProviderError(
                    "NO_IMAGE_DATA",
                    "No transformed image generated",
                    "Try a different prompt or strength"
                )
            
            image_data = result['data'][0]
            if 'url' in image_data:
                img_response = requests.get(image_data['url'], timeout=30)
                return img_response.content, {"used_edits": True}
            elif 'b64_json' in image_data:
                return base64.b64decode(image_data['b64_json']), {"used_edits": True}
            else:
                raise ImageProviderError(
                    "NO_IMAGE_DATA",
                    "No image data in response",
                    "Try again"
                )
                
        except ImageProviderError as e:
            if e.code == "EDITS_NOT_SUPPORTED":
                self._edits_supported = False
                raise e
            raise
    
    def _remove_bg(self, image_bytes: bytes, mask_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
        """Remove background using mask and inpainting"""
        try:
            files = {
                'image': ('image.png', BytesIO(image_bytes), 'image/png'),
                'mask': ('mask.png', BytesIO(mask_bytes), 'image/png')
            }
            
            data = {
                'model': self.model_id,
                'prompt': 'transparent background, preserve subject, clean cutout'
            }
            
            response = self._make_request("edits",
                                        headers={k: v for k, v in self.headers.items() if k != 'Content-Type'},
                                        files=files,
                                        data=data)
            
            result = self._handle_response(response, "remove-bg")
            self._edits_supported = True
            
            if 'data' not in result or not result['data']:
                raise ImageProviderError(
                    "NO_IMAGE_DATA",
                    "Background removal failed",
                    "Try a different image or mask"
                )
            
            image_data = result['data'][0]
            if 'url' in image_data:
                img_response = requests.get(image_data['url'], timeout=30)
                return img_response.content, {"used_edits": True}
            elif 'b64_json' in image_data:
                return base64.b64decode(image_data['b64_json']), {"used_edits": True}
            else:
                raise ImageProviderError(
                    "NO_IMAGE_DATA",
                    "No image data in response",
                    "Try again"
                )
                
        except ImageProviderError as e:
            if e.code == "EDITS_NOT_SUPPORTED":
                self._edits_supported = False
                raise ImageProviderError(
                    "EDITS_NOT_SUPPORTED",
                    "Background removal not supported by this model",
                    "Try a different model or manual editing"
                )
            raise
    
    def _software_upscale(self, image_bytes: bytes, scale: int) -> bytes:
        """Software upscaling fallback using PIL"""
        try:
            img = Image.open(BytesIO(image_bytes))
            if img.mode == 'RGBA':
                # Preserve transparency
                new_size = (img.width * scale, img.height * scale)
                upscaled = img.resize(new_size, Image.Resampling.BICUBIC)
            else:
                # Convert to RGB for JPEG compatibility
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                new_size = (img.width * scale, img.height * scale)
                upscaled = img.resize(new_size, Image.Resampling.BICUBIC)
            
            # Save to bytes
            output = BytesIO()
            format_type = 'PNG' if img.mode == 'RGBA' else 'JPEG'
            upscaled.save(output, format=format_type, quality=95)
            return output.getvalue()
            
        except Exception as e:
            raise ImageProviderError(
                "UPSCALE_FAILED",
                f"Software upscaling failed: {str(e)[:100]}",
                "Try a smaller image or different format"
            )
    
    def _upscale(self, image_bytes: bytes, scale: int, prompt: Optional[str] = None) -> Tuple[bytes, Dict[str, Any]]:
        """Upscale image by regenerating at larger size or software fallback"""
        # Try AI upscaling first by regenerating
        if prompt:
            try:
                # Get original size and calculate new size
                img = Image.open(BytesIO(image_bytes))
                new_width = min(img.width * scale, 2048)
                new_height = min(img.height * scale, 2048)
                
                # Regenerate at larger size
                upscaled_bytes = self._text2img(f"{prompt}, high resolution, detailed", f"{new_width}x{new_height}")
                return upscaled_bytes, {"used_edits": False, "software_upscale": False}
                
            except Exception:
                # Fall back to software upscale
                pass
        
        # Software upscale fallback
        try:
            upscaled_bytes = self._software_upscale(image_bytes, scale)
            return upscaled_bytes, {"used_edits": False, "software_upscale": True}
        except Exception as e:
            raise ImageProviderError(
                "UPSCALE_FAILED",
                "Both AI and software upscaling failed",
                "Try a smaller scale or different image"
            )
    
    def _face_restore(self, image_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
        """Restore faces in image"""
        try:
            files = {
                'image': ('image.png', BytesIO(image_bytes), 'image/png')
            }
            
            data = {
                'model': self.model_id,
                'prompt': 'restore facial details, natural skin tone, keep identity, enhance face quality'
            }
            
            response = self._make_request("edits",
                                        headers={k: v for k, v in self.headers.items() if k != 'Content-Type'},
                                        files=files,
                                        data=data)
            
            result = self._handle_response(response, "face-restore")
            self._edits_supported = True
            
            if 'data' not in result or not result['data']:
                raise ImageProviderError(
                    "NO_IMAGE_DATA",
                    "Face restoration failed",
                    "Try a different image with clearer faces"
                )
            
            image_data = result['data'][0]
            if 'url' in image_data:
                img_response = requests.get(image_data['url'], timeout=30)
                return img_response.content, {"used_edits": True}
            elif 'b64_json' in image_data:
                return base64.b64decode(image_data['b64_json']), {"used_edits": True}
            else:
                raise ImageProviderError(
                    "NO_IMAGE_DATA",
                    "No image data in response",
                    "Try again"
                )
                
        except ImageProviderError as e:
            if e.code == "EDITS_NOT_SUPPORTED":
                self._edits_supported = False
                raise ImageProviderError(
                    "EDITS_NOT_SUPPORTED",
                    "Face restoration not supported by this model",
                    "Try a different model or manual editing"
                )
            raise

def run_image_task(
    task: Literal["text2img", "transform", "remove-bg", "upscale", "face-restore"],
    prompt: Optional[str] = None,
    size: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    mask_bytes: Optional[bytes] = None,
    strength: Optional[float] = None,
    scale: Optional[int] = None
) -> Dict[str, Any]:
    """
    Unified entry point for all image tasks
    Returns dict with success/error information
    """
    try:
        provider = ImageProvider()
        
        # Set defaults
        if size is None:
            size = "1024x1024"
        if strength is None:
            strength = 0.6
        if scale is None:
            scale = 2
        
        # Validate inputs based on task
        if task == "text2img":
            if not prompt:
                raise ImageProviderError("MISSING_PROMPT", "Prompt is required for text2img", "Provide a descriptive prompt")
            
            result_bytes = provider._text2img(prompt, size)
            flags = {"used_edits": False, "software_upscale": False}
            
        elif task == "transform":
            if not image_bytes:
                raise ImageProviderError("MISSING_IMAGE", "Image is required for transform", "Upload an image file")
            if not prompt:
                raise ImageProviderError("MISSING_PROMPT", "Prompt is required for transform", "Provide a transformation prompt")
            
            provider._validate_image_bytes(image_bytes)
            result_bytes, flags = provider._transform(image_bytes, prompt, strength, size)
            
        elif task == "remove-bg":
            if not image_bytes:
                raise ImageProviderError("MISSING_IMAGE", "Image is required for remove-bg", "Upload an image file")
            if not mask_bytes:
                raise ImageProviderError("MISSING_MASK", "Mask is required for remove-bg", "Provide a mask image")
            
            provider._validate_image_bytes(image_bytes)
            provider._validate_image_bytes(mask_bytes)
            result_bytes, flags = provider._remove_bg(image_bytes, mask_bytes)
            
        elif task == "upscale":
            if not image_bytes:
                raise ImageProviderError("MISSING_IMAGE", "Image is required for upscale", "Upload an image file")
            
            if scale not in [2, 4]:
                scale = 2
            
            provider._validate_image_bytes(image_bytes)
            result_bytes, flags = provider._upscale(image_bytes, scale, prompt)
            
        elif task == "face-restore":
            if not image_bytes:
                raise ImageProviderError("MISSING_IMAGE", "Image is required for face-restore", "Upload an image with faces")
            
            provider._validate_image_bytes(image_bytes)
            result_bytes, flags = provider._face_restore(image_bytes)
            
        else:
            raise ImageProviderError("INVALID_TASK", f"Unknown task: {task}", "Use text2img, transform, remove-bg, upscale, or face-restore")
        
        # Return success response
        return {
            "ok": True,
            "format": "base64",
            "data": base64.b64encode(result_bytes).decode('utf-8'),
            "mime": "image/png" if task == "remove-bg" else "image/jpeg",
            "flags": flags
        }
        
    except ImageProviderError as e:
        logger.error(f"ImageProvider error in {task}: {e.message}")
        return {
            "ok": False,
            "code": e.code,
            "message": e.message,
            "hint": e.hint
        }
    except Exception as e:
        logger.error(f"Unexpected error in {task}: {e}")
        return {
            "ok": False,
            "code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred",
            "hint": "Try again or contact support"
        }

# Startup validation
def validate_configuration():
    """Validate configuration on startup"""
    token = os.getenv('DEEPINFRA_TOKEN')
    model_id = os.getenv('MODEL_ID')
    
    if not token:
        raise SystemExit("❌ STARTUP FAILED: DEEPINFRA_TOKEN environment variable is required")
    
    if not model_id:
        raise SystemExit("❌ STARTUP FAILED: MODEL_ID environment variable is required")
    
    logger.info(f"✅ ImageProvider configured: model={model_id}, token=...{token[-6:]}")

# Initialize on import
validate_configuration()
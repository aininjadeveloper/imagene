"""
DeepInfra API client for ImageGene
Handles all image generation and processing through DeepInfra endpoints
"""
import os
import base64
import logging
import requests
from io import BytesIO
from PIL import Image
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

class DeepInfraError(Exception):
    """Custom exception for DeepInfra API errors"""
    def __init__(self, message: str, status_code: int = 500, provider: str = "deepinfra", model: str = "", response: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.provider = provider
        self.model = model
        self.response = response[:200] if response else ""  # Truncate response

class DeepInfraClient:
    """Client for DeepInfra API operations"""
    
    def __init__(self):
        self.token = os.getenv('DEEPINFRA_TOKEN')
        if not self.token:
            raise DeepInfraError("DEEPINFRA_TOKEN not found in environment variables", 503)
        
        self.base_url = "https://api.deepinfra.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "User-Agent": "ImageGene/1.0"
        }
        
        # Model endpoints
        self.sdxl_turbo_id = os.getenv('SDXL_TURBO_ID', 'stabilityai/sdxl-turbo')
        self.transform_mode = os.getenv('TRANSFORM_MODE', 'turbo')
        self.sdxl_img2img_endpoint = os.getenv('SDXL_IMG2IMG_ENDPOINT', 'stability-ai/sdxl')
        self.rmbg_endpoint = os.getenv('RMBG_ENDPOINT')
        self.esrgan_endpoint = os.getenv('ESRGAN_ENDPOINT')
        self.gfpgan_endpoint = os.getenv('GFPGAN_ENDPOINT')
    
    def _parse_size(self, size: str) -> Tuple[int, int]:
        """Parse size string like '1024x1024' to width, height"""
        if not size:
            return 1024, 1024
        
        try:
            if 'x' in size.lower():
                w, h = size.lower().split('x')
                width, height = int(w), int(h)
            else:
                width = height = int(size)
            
            # Cap at 2048
            width = min(max(width, 256), 2048)
            height = min(max(height, 256), 2048)
            
            return width, height
        except:
            return 1024, 1024
    
    def _validate_image_bytes(self, image_bytes: bytes) -> bytes:
        """Validate and limit image bytes (≤ 15MB)"""
        if len(image_bytes) > 15 * 1024 * 1024:  # 15MB
            raise DeepInfraError("Image file too large (max 15MB)", 413)
        
        try:
            # Verify it's a valid image
            Image.open(BytesIO(image_bytes)).verify()
            return image_bytes
        except Exception as e:
            raise DeepInfraError(f"Invalid image format: {e}", 400)
    
    def _handle_response(self, response: requests.Response, operation: str) -> dict:
        """Handle API response and errors"""
        try:
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            error_text = response.text[:200] if response.text else str(e)
            logger.error(f"DeepInfra {operation} error {response.status_code}: {error_text}")
            raise DeepInfraError(
                f"{operation} failed: {error_text}",
                response.status_code,
                response=error_text
            )
        except Exception as e:
            logger.error(f"DeepInfra {operation} error: {e}")
            raise DeepInfraError(f"{operation} failed: {e}", 500)
    
    def gen_text_image(self, prompt: str, size: str = "1024x1024") -> bytes:
        """Generate image from text prompt using SDXL Turbo"""
        url = f"{self.base_url}/openai/images/generations"
        
        payload = {
            "model": self.sdxl_turbo_id,
            "prompt": prompt,
            "size": size,
            "n": 1,
            "response_format": "url"  # or "b64_json" depending on DeepInfra format
        }
        
        logger.info(f"Generating image with {self.sdxl_turbo_id}: {prompt[:50]}...")
        
        try:
            response = requests.post(url, json=payload, headers=self.headers, timeout=60)
            result = self._handle_response(response, "text2img")
            
            # Handle different response formats
            if 'data' in result and result['data']:
                image_data = result['data'][0]
                
                if 'url' in image_data:
                    # Download from URL
                    img_response = requests.get(image_data['url'], timeout=30)
                    img_response.raise_for_status()
                    return img_response.content
                
                elif 'b64_json' in image_data:
                    # Decode base64
                    return base64.b64decode(image_data['b64_json'])
            
            raise DeepInfraError("No image data in response", 500, response=str(result))
            
        except Exception as e:
            if isinstance(e, DeepInfraError):
                raise
            logger.error(f"Text2img error: {e}")
            raise DeepInfraError(f"Image generation failed: {e}", 500)
    
    def transform_img(self, image_bytes: bytes, prompt: str, strength: float = 0.6, size: str = "1024x1024") -> bytes:
        """Transform image using img2img"""
        image_bytes = self._validate_image_bytes(image_bytes)
        
        if self.transform_mode == "turbo":
            return self._transform_turbo(image_bytes, prompt, strength, size)
        else:
            return self._transform_native(image_bytes, prompt, strength, size)
    
    def _transform_turbo(self, image_bytes: bytes, prompt: str, strength: float, size: str) -> bytes:
        """Transform using SDXL Turbo OpenAI-style edits"""
        url = f"{self.base_url}/openai/images/edits"
        
        # Convert to base64
        img_b64 = base64.b64encode(image_bytes).decode('utf-8')
        
        payload = {
            "model": self.sdxl_turbo_id,
            "image": img_b64,
            "prompt": prompt,
            "size": size,
            "n": 1,
            "response_format": "url"
        }
        
        # Add strength if supported
        if strength != 0.6:
            payload["image_guidance"] = strength
        
        logger.info(f"Transforming image with turbo mode: {prompt[:50]}...")
        
        try:
            response = requests.post(url, json=payload, headers=self.headers, timeout=60)
            
            if response.status_code in [400, 404] and "edits not supported" in response.text.lower():
                raise DeepInfraError(
                    "Your SDXL-Turbo endpoint does not support img2img. Set TRANSFORM_MODE=sdxl_native and provide SDXL_IMG2IMG_ENDPOINT in Settings.",
                    503,
                    model=self.sdxl_turbo_id
                )
            
            result = self._handle_response(response, "transform")
            
            # Extract image like text2img
            if 'data' in result and result['data']:
                image_data = result['data'][0]
                
                if 'url' in image_data:
                    img_response = requests.get(image_data['url'], timeout=30)
                    img_response.raise_for_status()
                    return img_response.content
                elif 'b64_json' in image_data:
                    return base64.b64decode(image_data['b64_json'])
            
            raise DeepInfraError("No image data in transform response", 500)
            
        except Exception as e:
            if isinstance(e, DeepInfraError):
                raise
            raise DeepInfraError(f"Transform failed: {e}", 500)
    
    def _transform_native(self, image_bytes: bytes, prompt: str, strength: float, size: str) -> bytes:
        """Transform using native SDXL inference"""
        url = f"{self.base_url}/inference/{self.sdxl_img2img_endpoint}"
        width, height = self._parse_size(size)
        
        files = {
            'image': ('image.png', BytesIO(image_bytes), 'image/png')
        }
        
        data = {
            'prompt': prompt,
            'prompt_strength': strength,
            'num_inference_steps': 30,
            'guidance_scale': 7.5,
            'width': width,
            'height': height
        }
        
        logger.info(f"Transforming image with native SDXL: {prompt[:50]}...")
        
        try:
            response = requests.post(url, files=files, data=data, headers=self.headers, timeout=60)
            result = self._handle_response(response, "transform_native")
            
            # Handle different response formats from native inference
            if 'images' in result and result['images']:
                # Base64 encoded images
                img_b64 = result['images'][0]
                return base64.b64decode(img_b64)
            elif 'output' in result:
                # Direct output handling
                if isinstance(result['output'], str):
                    return base64.b64decode(result['output'])
                elif isinstance(result['output'], list):
                    return base64.b64decode(result['output'][0])
            
            raise DeepInfraError("No image data in native transform response", 500)
            
        except Exception as e:
            if isinstance(e, DeepInfraError):
                raise
            raise DeepInfraError(f"Native transform failed: {e}", 500)
    
    def remove_bg(self, image_bytes: bytes) -> bytes:
        """Remove background using RMBG"""
        if not self.rmbg_endpoint:
            raise DeepInfraError("RMBG_ENDPOINT not configured", 503, missing_env=True)
        
        image_bytes = self._validate_image_bytes(image_bytes)
        url = f"{self.base_url}/inference/{self.rmbg_endpoint}"
        
        files = {
            'image': ('image.png', BytesIO(image_bytes), 'image/png')
        }
        
        logger.info(f"Removing background with {self.rmbg_endpoint}")
        
        try:
            response = requests.post(url, files=files, headers=self.headers, timeout=60)
            result = self._handle_response(response, "remove_bg")
            
            # Handle response
            if 'output' in result:
                if isinstance(result['output'], str):
                    return base64.b64decode(result['output'])
                elif isinstance(result['output'], list):
                    return base64.b64decode(result['output'][0])
            elif 'images' in result and result['images']:
                return base64.b64decode(result['images'][0])
            
            raise DeepInfraError("No output in remove_bg response", 500)
            
        except Exception as e:
            if isinstance(e, DeepInfraError):
                raise
            raise DeepInfraError(f"Background removal failed: {e}", 500, model=self.rmbg_endpoint)
    
    def upscale(self, image_bytes: bytes, scale: int = 4) -> bytes:
        """Upscale image using Real-ESRGAN"""
        if not self.esrgan_endpoint:
            raise DeepInfraError("ESRGAN_ENDPOINT not configured", 503, missing_env=True)
        
        image_bytes = self._validate_image_bytes(image_bytes)
        
        if scale not in [2, 4]:
            scale = 4
        
        url = f"{self.base_url}/inference/{self.esrgan_endpoint}"
        
        files = {
            'image': ('image.png', BytesIO(image_bytes), 'image/png')
        }
        
        data = {
            'scale': str(scale)
        }
        
        logger.info(f"Upscaling image {scale}x with {self.esrgan_endpoint}")
        
        try:
            response = requests.post(url, files=files, data=data, headers=self.headers, timeout=120)
            result = self._handle_response(response, "upscale")
            
            # Handle response
            if 'output' in result:
                if isinstance(result['output'], str):
                    return base64.b64decode(result['output'])
                elif isinstance(result['output'], list):
                    return base64.b64decode(result['output'][0])
            elif 'images' in result and result['images']:
                return base64.b64decode(result['images'][0])
            
            raise DeepInfraError("No output in upscale response", 500)
            
        except Exception as e:
            if isinstance(e, DeepInfraError):
                raise
            raise DeepInfraError(f"Upscale failed: {e}", 500, model=self.esrgan_endpoint)
    
    def face_restore(self, image_bytes: bytes) -> bytes:
        """Restore faces using GFPGAN"""
        if not self.gfpgan_endpoint:
            raise DeepInfraError("GFPGAN_ENDPOINT not configured", 503, missing_env=True)
        
        image_bytes = self._validate_image_bytes(image_bytes)
        url = f"{self.base_url}/inference/{self.gfpgan_endpoint}"
        
        files = {
            'image': ('image.png', BytesIO(image_bytes), 'image/png')
        }
        
        data = {
            'strength': '1.0'  # Default strength
        }
        
        logger.info(f"Restoring faces with {self.gfpgan_endpoint}")
        
        try:
            response = requests.post(url, files=files, data=data, headers=self.headers, timeout=60)
            result = self._handle_response(response, "face_restore")
            
            # Handle response
            if 'output' in result:
                if isinstance(result['output'], str):
                    return base64.b64decode(result['output'])
                elif isinstance(result['output'], list):
                    return base64.b64decode(result['output'][0])
            elif 'images' in result and result['images']:
                return base64.b64decode(result['images'][0])
            
            raise DeepInfraError("No output in face_restore response", 500)
            
        except Exception as e:
            if isinstance(e, DeepInfraError):
                raise
            raise DeepInfraError(f"Face restore failed: {e}", 500, model=self.gfpgan_endpoint)
    
    def inpaint(self, image_bytes: bytes, mask_bytes: bytes, prompt: str, size: str = "1024x1024") -> bytes:
        """Inpaint image with mask (optional feature)"""
        if not self.sdxl_img2img_endpoint:
            raise DeepInfraError("SDXL_IMG2IMG_ENDPOINT not configured for inpainting", 503)
        
        image_bytes = self._validate_image_bytes(image_bytes)
        mask_bytes = self._validate_image_bytes(mask_bytes)
        
        url = f"{self.base_url}/inference/{self.sdxl_img2img_endpoint}"
        width, height = self._parse_size(size)
        
        files = {
            'image': ('image.png', BytesIO(image_bytes), 'image/png'),
            'mask': ('mask.png', BytesIO(mask_bytes), 'image/png')
        }
        
        data = {
            'prompt': prompt,
            'prompt_strength': 0.8,
            'width': width,
            'height': height
        }
        
        logger.info(f"Inpainting with {self.sdxl_img2img_endpoint}: {prompt[:50]}...")
        
        try:
            response = requests.post(url, files=files, data=data, headers=self.headers, timeout=60)
            result = self._handle_response(response, "inpaint")
            
            if 'output' in result:
                if isinstance(result['output'], str):
                    return base64.b64decode(result['output'])
                elif isinstance(result['output'], list):
                    return base64.b64decode(result['output'][0])
            
            raise DeepInfraError("No output in inpaint response", 500)
            
        except Exception as e:
            if isinstance(e, DeepInfraError):
                raise
            raise DeepInfraError(f"Inpaint failed: {e}", 500)


# Global client instance
_client = None

def get_client() -> DeepInfraClient:
    """Get or create DeepInfra client instance"""
    global _client
    if _client is None:
        _client = DeepInfraClient()
    return _client
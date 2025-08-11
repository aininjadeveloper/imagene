"""
DeepInfra HTTP client for AI image processing
Primary provider with comprehensive model support
"""
import os
import requests
import base64
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class ProviderError(Exception):
    """Raised when provider operation fails"""
    def __init__(self, code: int, detail: str):
        self.code = code
        self.detail = detail
        super().__init__(f"Provider error {code}: {detail}")

class DeepInfraClient:
    """DeepInfra API client for image generation and processing"""
    
    def __init__(self):
        self.api_key = os.environ.get('DEEPINFRA_API_KEY')
        self.base_url = os.environ.get('DEEPINFRA_BASE', 'https://api.deepinfra.com/v1')
        
        if not self.api_key:
            logger.warning("DEEPINFRA_API_KEY not found - DeepInfra provider will not work")
        
        self.headers = {
            'Authorization': f'bearer {self.api_key}' if self.api_key else '',
            'Content-Type': 'application/json'
        }
    
    def infer(self, model: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make inference request to DeepInfra"""
        url = f"{self.base_url}/inference/{model}"
        
        logger.info(f"DeepInfra inference: {model}")
        
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=120)
            
            if response.status_code == 200:
                return response.json()
            else:
                error_detail = response.text[:300] if response.text else "Unknown error"
                raise ProviderError(response.status_code, error_detail)
                
        except requests.exceptions.Timeout:
            raise ProviderError(504, "Request timed out")
        except requests.exceptions.RequestException as e:
            raise ProviderError(500, f"Network error: {str(e)}")
    
    def _extract_image_bytes(self, response: Dict[str, Any]) -> bytes:
        """Extract PNG bytes from various DeepInfra response formats"""
        
        # Format 1: {"images": ["data:image/png;base64,..."]}
        if 'images' in response and response['images']:
            image_data = response['images'][0]
            if image_data.startswith('data:image/'):
                # Extract base64 part
                base64_data = image_data.split(',', 1)[1]
                return base64.b64decode(base64_data)
            else:
                # Direct base64
                return base64.b64decode(image_data)
        
        # Format 2: {"image": {"url": "https://..."}}
        if 'image' in response and 'url' in response['image']:
            url = response['image']['url']
            img_response = requests.get(url, timeout=30)
            return img_response.content
        
        # Format 3: {"output": "<base64>"}
        if 'output' in response:
            return base64.b64decode(response['output'])
        
        # Format 4: Direct base64 in response
        if isinstance(response, str):
            return base64.b64decode(response)
        
        raise ProviderError(422, f"Unknown response format: {list(response.keys())}")
    
    def img2img(self, model: str, prompt: str, image_b64: str, strength: float = 0.6, steps: int = 25) -> bytes:
        """Image-to-image transformation"""
        payload = {
            "prompt": prompt,
            "image": image_b64,
            "strength": strength,
            "num_inference_steps": steps,
            "guidance_scale": 7.5
        }
        
        response = self.infer(model, payload)
        return self._extract_image_bytes(response)
    
    def inpaint(self, model: str, prompt: str, image_b64: str, mask_b64: str, steps: int = 35) -> bytes:
        """Image inpainting with mask"""
        payload = {
            "prompt": prompt,
            "image": image_b64,
            "mask_image": mask_b64,
            "task": "inpaint",
            "num_inference_steps": steps,
            "guidance_scale": 7.5
        }
        
        response = self.infer(model, payload)
        return self._extract_image_bytes(response)
    
    def upscale(self, model: str, image_b64: str, scale: int = 2) -> bytes:
        """Image upscaling"""
        # Use multipart form data for Real-ESRGAN model
        url = f"{self.base_url}/inference/{model}"
        
        # Decode base64 to bytes for file upload
        import base64
        image_bytes = base64.b64decode(image_b64)
        
        files = {
            'image': ('image.png', image_bytes, 'image/png')
        }
        
        data = {
            'scale': str(scale)
        }
        
        headers = {
            'Authorization': f'bearer {self.api_key}' if self.api_key else ''
        }
        
        logger.info(f"DeepInfra upscale: {model}")
        
        try:
            response = requests.post(url, headers=headers, files=files, data=data, timeout=120)
            
            if response.status_code == 200:
                # Response should be image bytes directly
                return response.content
            else:
                error_detail = response.text[:300] if response.text else "Unknown error"
                raise ProviderError(response.status_code, error_detail)
                
        except requests.exceptions.Timeout:
            raise ProviderError(504, "Request timed out")
        except requests.exceptions.RequestException as e:
            raise ProviderError(500, f"Network error: {str(e)}")
    
    def remove_bg(self, model: str, image_b64: str) -> bytes:
        """Background removal"""
        # Use multipart form data for RMBG model
        url = f"{self.base_url}/inference/{model}"
        
        # Decode base64 to bytes for file upload
        import base64
        image_bytes = base64.b64decode(image_b64)
        
        files = {
            'image': ('image.png', image_bytes, 'image/png')
        }
        
        headers = {
            'Authorization': f'bearer {self.api_key}' if self.api_key else ''
        }
        
        logger.info(f"DeepInfra remove_bg: {model}")
        
        try:
            response = requests.post(url, headers=headers, files=files, timeout=120)
            
            if response.status_code == 200:
                # Response should be image bytes directly
                return response.content
            else:
                error_detail = response.text[:300] if response.text else "Unknown error"
                raise ProviderError(response.status_code, error_detail)
                
        except requests.exceptions.Timeout:
            raise ProviderError(504, "Request timed out")
        except requests.exceptions.RequestException as e:
            raise ProviderError(500, f"Network error: {str(e)}")

# Global instance
deepinfra_client = DeepInfraClient()
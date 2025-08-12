"""
Open Source API integrations for image processing
- Background removal via Remove.bg API
- Face restoration via HuggingFace GFPGAN
- Image transformation via HuggingFace Diffusers
"""

import os
import requests
import base64
import json
import logging
from typing import Tuple, Dict, Any, Optional
from io import BytesIO
import time

logger = logging.getLogger(__name__)

class OpenSourceAPIError(Exception):
    """Exception for open source API errors"""
    def __init__(self, code: str, message: str, hint: str = ""):
        self.code = code
        self.message = message
        self.hint = hint
        super().__init__(message)

class BackgroundRemovalAPI:
    """Background removal using Remove.bg API"""
    
    def __init__(self):
        self.api_key = os.getenv('REMOVEBG_API_KEY')
        self.base_url = "https://api.remove.bg/v1.0/removebg"
    
    def remove_background(self, image_bytes: bytes) -> bytes:
        """Remove background from image"""
        try:
            if not self.api_key:
                raise OpenSourceAPIError(
                    "MISSING_API_KEY",
                    "Remove.bg API key not found",
                    "Set REMOVEBG_API_KEY environment variable"
                )
            
            files = {'image_file': ('image.png', BytesIO(image_bytes), 'image/png')}
            data = {'size': 'auto'}
            headers = {'X-Api-Key': self.api_key}
            
            response = requests.post(
                self.base_url,
                files=files,
                data=data,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.content
            elif response.status_code == 402:
                raise OpenSourceAPIError(
                    "INSUFFICIENT_CREDITS",
                    "Remove.bg API credits exhausted",
                    "Check your Remove.bg account balance"
                )
            else:
                raise OpenSourceAPIError(
                    "API_ERROR",
                    f"Remove.bg API error: {response.status_code}",
                    "Check API key and image format"
                )
                
        except requests.RequestException as e:
            raise OpenSourceAPIError(
                "NETWORK_ERROR",
                f"Network error: {str(e)}",
                "Check internet connection"
            )

class GFPGANFaceRestoreAPI:
    """Face restoration using HuggingFace GFPGAN Space"""
    
    def __init__(self):
        self.hf_token = os.getenv('HF_AUTH')
        self.space_url = "https://huggingface.co/spaces/Xintao/GFPGAN"
        self.api_url = "https://xintao-gfpgan.hf.space/api/predict"
    
    def restore_faces(self, image_bytes: bytes) -> bytes:
        """Restore faces in image using GFPGAN"""
        try:
            # Convert image to base64
            image_b64 = base64.b64encode(image_bytes).decode('utf-8')
            data_url = f"data:image/png;base64,{image_b64}"
            
            payload = {
                "data": [
                    data_url,  # input image
                    2,         # upscale factor
                    True       # face enhancement
                ]
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            if self.hf_token:
                headers['Authorization'] = f'Bearer {self.hf_token}'
            
            response = requests.post(
                self.api_url,
                json=payload,
                headers=headers,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                
                if 'data' in result and result['data']:
                    # Extract result image (usually base64 encoded)
                    output_data = result['data'][0]
                    
                    if output_data.startswith('data:image'):
                        # Remove data URL prefix
                        base64_data = output_data.split(',')[1]
                        return base64.b64decode(base64_data)
                    else:
                        # Direct base64
                        return base64.b64decode(output_data)
                else:
                    raise OpenSourceAPIError(
                        "NO_OUTPUT",
                        "GFPGAN returned no output",
                        "Try a different image with clear faces"
                    )
            else:
                raise OpenSourceAPIError(
                    "API_ERROR",
                    f"GFPGAN API error: {response.status_code}",
                    "HuggingFace Space may be unavailable"
                )
                
        except requests.RequestException as e:
            raise OpenSourceAPIError(
                "NETWORK_ERROR",
                f"Network error: {str(e)}",
                "Check internet connection"
            )

class HuggingFaceImg2ImgAPI:
    """Image transformation using HuggingFace Inference API"""
    
    def __init__(self):
        self.hf_token = os.getenv('HF_AUTH')
        self.model_id = "stable-diffusion-v1-5/stable-diffusion-v1-5"
        self.api_url = f"https://api-inference.huggingface.co/models/{self.model_id}"
    
    def transform_image(self, image_bytes: bytes, prompt: str, strength: float = 0.7) -> bytes:
        """Transform image using img2img"""
        try:
            if not self.hf_token:
                raise OpenSourceAPIError(
                    "MISSING_TOKEN",
                    "HuggingFace token not found",
                    "Set HF_AUTH environment variable"
                )
            
            headers = {
                'Authorization': f'Bearer {self.hf_token}',
                'Content-Type': 'application/json'
            }
            
            # Convert image to base64
            image_b64 = base64.b64encode(image_bytes).decode('utf-8')
            
            payload = {
                "inputs": prompt,
                "parameters": {
                    "strength": strength,
                    "guidance_scale": 7.5,
                    "num_inference_steps": 50
                },
                "options": {
                    "wait_for_model": True
                },
                "image": image_b64
            }
            
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                return response.content
            elif response.status_code == 503:
                # Model loading, wait and retry
                time.sleep(10)
                response = requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=60
                )
                if response.status_code == 200:
                    return response.content
                else:
                    raise OpenSourceAPIError(
                        "MODEL_LOADING",
                        "HuggingFace model is loading",
                        "Please wait a few minutes and try again"
                    )
            else:
                raise OpenSourceAPIError(
                    "API_ERROR",
                    f"HuggingFace API error: {response.status_code}",
                    "Check token and model availability"
                )
                
        except requests.RequestException as e:
            raise OpenSourceAPIError(
                "NETWORK_ERROR",
                f"Network error: {str(e)}",
                "Check internet connection"
            )

# Factory function to get the appropriate API
def get_background_removal_api():
    """Get background removal API instance"""
    return BackgroundRemovalAPI()

def get_face_restore_api():
    """Get face restoration API instance"""
    return GFPGANFaceRestoreAPI()

def get_img2img_api():
    """Get image transformation API instance"""
    return HuggingFaceImg2ImgAPI()

# Test function
def test_apis():
    """Test all APIs for configuration"""
    results = {}
    
    # Test Remove.bg
    try:
        bg_api = get_background_removal_api()
        if bg_api.api_key:
            results['remove_bg'] = "✅ Configured"
        else:
            results['remove_bg'] = "❌ Missing REMOVEBG_API_KEY"
    except Exception as e:
        results['remove_bg'] = f"❌ Error: {e}"
    
    # Test GFPGAN
    try:
        face_api = get_face_restore_api()
        results['face_restore'] = "✅ Available (HuggingFace Space)"
    except Exception as e:
        results['face_restore'] = f"❌ Error: {e}"
    
    # Test HuggingFace
    try:
        img2img_api = get_img2img_api()
        if img2img_api.hf_token:
            results['img2img'] = "✅ Configured"
        else:
            results['img2img'] = "❌ Missing HF_AUTH"
    except Exception as e:
        results['img2img'] = f"❌ Error: {e}"
    
    return results

if __name__ == "__main__":
    # Test configuration
    results = test_apis()
    for service, status in results.items():
        print(f"{service}: {status}")
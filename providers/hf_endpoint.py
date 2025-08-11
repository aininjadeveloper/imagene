"""
Generic Hugging Face Inference Endpoints provider
"""
import os
import requests
import base64
import logging
from typing import Dict, Any, Optional
from io import BytesIO

logger = logging.getLogger(__name__)

class HuggingFaceEndpoint:
    def __init__(self):
        self.auth_token = os.getenv('HF_AUTH', 'Bearer your-hf-token')
        self.headers = {
            'Authorization': self.auth_token,
            'Content-Type': 'application/json'
        }

    def call_endpoint(self, endpoint_url: str, image_b64: str, 
                     additional_params: Dict = None) -> Dict[str, Any]:
        """Generic call to HF endpoint with base64 image"""
        try:
            payload = {
                "inputs": image_b64
            }
            
            if additional_params is not None:
                payload.update(additional_params)
            
            response = requests.post(
                endpoint_url, 
                json=payload, 
                headers=self.headers, 
                timeout=60
            )
            
            if response.status_code == 200:
                # Handle different response formats
                content_type = response.headers.get('content-type', '')
                
                if 'application/json' in content_type:
                    result = response.json()
                    # Extract base64 image from various possible response formats
                    image_data = None
                    if isinstance(result, list) and len(result) > 0:
                        image_data = result[0].get('generated_image') or result[0].get('image')
                    elif isinstance(result, dict):
                        image_data = result.get('generated_image') or result.get('image') or result.get('output')
                    
                    return {
                        "success": True,
                        "image_data": image_data,
                        "raw_response": result
                    }
                else:
                    # Binary response - convert to base64
                    image_b64 = base64.b64encode(response.content).decode('utf-8')
                    return {
                        "success": True,
                        "image_data": image_b64
                    }
            else:
                logger.error(f"HF Endpoint error: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"Endpoint error: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"HF Endpoint call error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def remove_background(self, image_b64: str) -> Dict[str, Any]:
        """Remove background using configured endpoint"""
        endpoint_url = os.getenv('HF_BG_ENDPOINT')
        if not endpoint_url:
            return {
                "success": False,
                "error": "Background removal endpoint not configured"
            }
        
        return self.call_endpoint(endpoint_url, image_b64)

    def upscale_image(self, image_b64: str, scale: int = 2) -> Dict[str, Any]:
        """Upscale image using Real-ESRGAN endpoint"""
        endpoint_url = os.getenv('HF_UPSCALE_ENDPOINT')
        if not endpoint_url:
            return {
                "success": False,
                "error": "Upscale endpoint not configured"
            }
        
        params = {"scale_factor": scale} if scale != 2 else {}
        return self.call_endpoint(endpoint_url, image_b64, params)

    def enhance_image(self, image_b64: str) -> Dict[str, Any]:
        """Enhance/unblur image"""
        endpoint_url = os.getenv('HF_UNBLUR_ENDPOINT')
        if not endpoint_url:
            return {
                "success": False,
                "error": "Enhancement endpoint not configured"
            }
        
        return self.call_endpoint(endpoint_url, image_b64)

    def restore_face(self, image_b64: str) -> Dict[str, Any]:
        """Restore faces in image"""
        endpoint_url = os.getenv('HF_FACE_ENDPOINT')
        if not endpoint_url:
            return {
                "success": False,
                "error": "Face restoration endpoint not configured"
            }
        
        return self.call_endpoint(endpoint_url, image_b64)
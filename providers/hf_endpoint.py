"""
HuggingFace Inference Endpoints provider for ImageGene
Handles background removal, upscaling, face restoration, and other image processing
"""
import os
import requests
import base64
import logging
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)

class HFEndpointProvider:
    def __init__(self):
        self.auth_token = os.environ.get("HF_AUTH")
        if not self.auth_token:
            logger.warning("HF_AUTH not found. HuggingFace endpoints will not work.")
    
    def post_image(self, endpoint_url: str, image_b64: str, extra: Optional[dict] = None) -> bytes:
        """Generic HuggingFace endpoint call with image"""
        if not endpoint_url:
            raise ValueError("Endpoint URL not configured")
        
        if not self.auth_token:
            raise ValueError("HF_AUTH token not configured")
        
        headers = {
            "Authorization": self.auth_token,
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": {
                "image": image_b64
            }
        }
        
        if extra:
            payload["inputs"].update(extra)
        
        try:
            response = requests.post(endpoint_url, json=payload, headers=headers, timeout=120)
            response.raise_for_status()
            result = response.json()
            
            return self._extract_image_bytes(result)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"HuggingFace endpoint error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text[:300]}")
            raise
    
    def _extract_image_bytes(self, result: dict) -> bytes:
        """Extract image bytes from HF endpoint response"""
        # Format 1: {"images": [...]}
        if "images" in result and result["images"]:
            image_data = result["images"][0]
            if isinstance(image_data, str):
                if image_data.startswith("data:image"):
                    b64_data = image_data.split(",")[1]
                    return base64.b64decode(b64_data)
                return base64.b64decode(image_data)
        
        # Format 2: {"image": "data:image/..."}
        if "image" in result and isinstance(result["image"], str):
            image_data = result["image"]
            if image_data.startswith("data:image"):
                b64_data = image_data.split(",")[1]
                return base64.b64decode(b64_data)
            return base64.b64decode(image_data)
        
        # Format 3: {"image": {"url": "..."}}
        if "image" in result and isinstance(result["image"], dict) and "url" in result["image"]:
            url = result["image"]["url"]
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.content
        
        # Format 4: Direct bytes response
        if isinstance(result, bytes):
            return result
        
        raise ValueError(f"Unsupported HF response format: {list(result.keys()) if isinstance(result, dict) else type(result)}")

# Global instance
hf_endpoint = HFEndpointProvider()
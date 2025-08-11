"""
DeepInfra API provider for ImageGene
Handles text-to-image, image-to-image, and inpainting operations
"""
import os
import requests
import base64
import logging
from typing import Dict, Optional, Any
from io import BytesIO
from PIL import Image

logger = logging.getLogger(__name__)

class DeepInfraProvider:
    def __init__(self):
        self.api_key = os.environ.get("DEEPINFRA_API_KEY") or os.environ.get("DEEPINFRA_TOKEN")
        self.base_url = os.environ.get("DEEPINFRA_BASE", "https://api.deepinfra.com/v1")
        
        if not self.api_key:
            logger.warning("DEEPINFRA_API_KEY not found. Image generation will fail.")
    
    def infer(self, model: str, payload: dict) -> dict:
        """Generic inference call to DeepInfra"""
        url = f"{self.base_url}/inference/{model}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=180)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"DeepInfra API error: {e}")
            raise
    
    def txt2img(self, model: str, prompt: str, negative: str = "", width: int = 1024, 
                height: int = 1024, steps: int = 25, seed: Optional[int] = None) -> bytes:
        """Text to image generation"""
        payload = {
            "prompt": prompt,
            "negative_prompt": negative,
            "width": width,
            "height": height,
            "num_inference_steps": steps,
            "guidance_scale": 7.5
        }
        
        if seed is not None:
            payload["seed"] = seed
        
        result = self.infer(model, payload)
        return self._extract_image_bytes(result)
    
    def img2img(self, model: str, prompt: str, image_b64: str, strength: float = 0.7, 
                steps: int = 25) -> bytes:
        """Image to image transformation"""
        payload = {
            "prompt": prompt,
            "image": image_b64,
            "strength": strength,
            "num_inference_steps": steps,
            "guidance_scale": 7.5
        }
        
        result = self.infer(model, payload)
        return self._extract_image_bytes(result)
    
    def inpaint(self, model: str, prompt: str, image_b64: str, mask_b64: str, 
                steps: int = 25) -> bytes:
        """Inpainting with image and mask"""
        payload = {
            "prompt": prompt,
            "image": image_b64,
            "mask": mask_b64,
            "num_inference_steps": steps,
            "guidance_scale": 7.5
        }
        
        try:
            result = self.infer(model, payload)
            return self._extract_image_bytes(result)
        except Exception as e:
            # Retry with alternative key names
            logger.info("Retrying inpaint with alternative key names")
            payload["init_image"] = payload.pop("image")
            payload["mask_image"] = payload.pop("mask")
            
            result = self.infer(model, payload)
            return self._extract_image_bytes(result)
    
    def _extract_image_bytes(self, result: dict) -> bytes:
        """Extract image bytes from various response formats"""
        # Format 1: {"images": ["data:image/png;base64,..."]}
        if "images" in result and result["images"]:
            image_data = result["images"][0]
            if image_data.startswith("data:image"):
                # Extract base64 part
                b64_data = image_data.split(",")[1]
                return base64.b64decode(b64_data)
            return base64.b64decode(image_data)
        
        # Format 2: {"image": {"url": "https://..."}}
        if "image" in result and isinstance(result["image"], dict) and "url" in result["image"]:
            url = result["image"]["url"]
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.content
        
        # Format 3: {"image": "data:image/png;base64,..."}
        if "image" in result and isinstance(result["image"], str):
            image_data = result["image"]
            if image_data.startswith("data:image"):
                b64_data = image_data.split(",")[1]
                return base64.b64decode(b64_data)
            return base64.b64decode(image_data)
        
        # Format 4: {"output": "<base64 string>"}
        if "output" in result:
            return base64.b64decode(result["output"])
        
        raise ValueError(f"Unsupported response format: {list(result.keys())}")

# Global instance
deepinfra = DeepInfraProvider()
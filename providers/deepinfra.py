"""
DeepInfra provider for text-to-image, img2img, and inpainting operations
"""
import os
import requests
import base64
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class DeepInfraProvider:
    def __init__(self):
        self.api_key = os.getenv('DEEPINFRA_TOKEN')  # Use existing env var
        self.base_url = "https://api.deepinfra.com/v1/inference"
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }

    def txt2img(self, prompt: str, model: str = "stabilityai/sdxl-turbo", 
                width: int = 1024, height: int = 1024, 
                num_inference_steps: int = 4, seed: Optional[int] = None, 
                negative_prompt: str = "") -> Dict[str, Any]:
        """Generate image from text prompt"""
        try:
            url = f"{self.base_url}/{model}"
            
            payload = {
                "prompt": prompt,
                "width": width,
                "height": height,
                "num_inference_steps": num_inference_steps,
                "negative_prompt": negative_prompt
            }
            
            if seed is not None:
                payload["seed"] = seed
            
            response = requests.post(url, json=payload, headers=self.headers, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "image_data": result.get("images", [None])[0],  # Base64 image
                    "metadata": {
                        "model": model,
                        "prompt": prompt,
                        "dimensions": f"{width}x{height}",
                        "steps": num_inference_steps
                    }
                }
            else:
                logger.error(f"DeepInfra API error: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"DeepInfra txt2img error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def img2img(self, prompt: str, image_b64: str, strength: float = 0.7,
                model: str = "stabilityai/sdxl-turbo", 
                num_inference_steps: int = 4) -> Dict[str, Any]:
        """Transform existing image based on prompt"""
        try:
            url = f"{self.base_url}/{model}"
            
            payload = {
                "prompt": prompt,
                "image": f"data:image/png;base64,{image_b64}",
                "strength": strength,
                "num_inference_steps": num_inference_steps
            }
            
            response = requests.post(url, json=payload, headers=self.headers, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "image_data": result.get("images", [None])[0],
                    "metadata": {
                        "model": model,
                        "prompt": prompt,
                        "strength": strength,
                        "steps": num_inference_steps
                    }
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"DeepInfra img2img error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def inpaint(self, prompt: str, image_b64: str, mask_b64: str,
                model: str = "stabilityai/stable-diffusion-xl-base-1.0",
                num_inference_steps: int = 40) -> Dict[str, Any]:
        """Inpaint image using mask"""
        try:
            url = f"{self.base_url}/{model}"
            
            payload = {
                "prompt": prompt,
                "image": f"data:image/png;base64,{image_b64}",
                "mask": f"data:image/png;base64,{mask_b64}",
                "task": "inpaint",
                "num_inference_steps": num_inference_steps
            }
            
            response = requests.post(url, json=payload, headers=self.headers, timeout=90)
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "image_data": result.get("images", [None])[0],
                    "metadata": {
                        "model": model,
                        "prompt": prompt,
                        "task": "inpaint",
                        "steps": num_inference_steps
                    }
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"DeepInfra inpaint error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
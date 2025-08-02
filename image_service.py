import os
import requests
import logging
import random
from typing import Dict, List, Optional, Any

class ImageService:
    def __init__(self):
        self.api_key = os.getenv('DEEPINFRA_TOKEN', 'your_token_here')
        self.base_url = "https://api.deepinfra.com/v1/openai/images/generations"
        self.diffusion_model = "stabilityai/sd3.5-medium"  # Updated to latest available model
        self.upscale_model = "real-esrgan/RealESRGAN_x4plus"
        
        if self.api_key == 'your_token_here':
            logging.warning("DEEPINFRA_TOKEN not set properly. Please set it in your environment variables.")
    
    def generate_images(self, 
                       prompt: str,
                       negative_prompt: str = "",
                       width: int = 1024,
                       height: int = 1024,
                       guidance_scale: float = 7.0,
                       steps: int = 30,
                       seed: Optional[int] = None,
                       num_images: int = 1) -> Dict[str, Any]:
        """
        Generate images using DeepInfra's SD3.5 API with OpenAI-compatible format
        """
        try:
            # Generate random seed if not provided
            if seed is None:
                seed = random.randint(0, 2**32 - 1)
            
            # Build full prompt with negative prompt if provided
            full_prompt = prompt
            if negative_prompt:
                full_prompt += f". Negative: {negative_prompt}"
            
            # Prepare request payload for OpenAI-compatible API
            payload = {
                "prompt": full_prompt,
                "model": self.diffusion_model,
                "size": f"{width}x{height}",
                "n": num_images,
                "response_format": "b64_json"
            }
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            logging.info(f"Making request to: {self.base_url}")
            logging.info(f"Payload: {payload}")
            
            response = requests.post(self.base_url, json=payload, headers=headers, timeout=120)
            
            if response.status_code != 200:
                error_msg = f"API request failed with status {response.status_code}: {response.text}"
                logging.error(error_msg)
                return {"error": error_msg}
            
            result = response.json()
            
            # Extract base64 images from OpenAI-compatible response
            images = []
            if "data" in result:
                for item in result["data"]:
                    if "b64_json" in item:
                        images.append(item["b64_json"])
            
            if not images:
                error_msg = "No images returned from API"
                logging.error(error_msg)
                return {"error": error_msg}
            
            return {
                "images": images,
                "seed": seed,
                "prompt": prompt
            }
            
        except requests.exceptions.Timeout:
            error_msg = "Request timed out. Please try again."
            logging.error(error_msg)
            return {"error": error_msg}
        
        except requests.exceptions.RequestException as e:
            error_msg = f"Network error: {str(e)}"
            logging.error(error_msg)
            return {"error": error_msg}
        
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            logging.error(error_msg)
            return {"error": error_msg}
    
    def upscale_image(self, image_base64: str) -> Dict[str, Any]:
        """
        Upscale image - currently disabled as DeepInfra no longer offers Real-ESRGAN
        """
        error_msg = "Image upscaling is temporarily unavailable. DeepInfra no longer supports Real-ESRGAN. We're working on an alternative solution."
        logging.warning(error_msg)
        return {"error": error_msg}

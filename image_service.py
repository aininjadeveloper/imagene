import os
import requests
import logging
import random
from typing import Dict, List, Optional, Any

class ImageService:
    def __init__(self):
        self.api_key = os.getenv('DEEPINFRA_TOKEN', 'your_token_here')
        self.base_url = "https://api.deepinfra.com/v1/inference"
        self.diffusion_model = "stabilityai/stable-diffusion-xl-base-1.0"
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
        Generate images using DeepInfra's Stable Diffusion XL API
        """
        try:
            # Generate random seed if not provided
            if seed is None:
                seed = random.randint(0, 2**32 - 1)
            
            # Prepare request payload
            payload = {
                "prompt": prompt,
                "negative_prompt": negative_prompt,
                "width": width,
                "height": height,
                "guidance_scale": guidance_scale,
                "num_inference_steps": steps,
                "seed": seed,
                "num_images_per_prompt": num_images
            }
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            url = f"{self.base_url}/{self.diffusion_model}"
            
            logging.info(f"Making request to: {url}")
            logging.info(f"Payload: {payload}")
            
            response = requests.post(url, json=payload, headers=headers, timeout=120)
            
            if response.status_code != 200:
                error_msg = f"API request failed with status {response.status_code}: {response.text}"
                logging.error(error_msg)
                return {"error": error_msg}
            
            result = response.json()
            
            # Extract base64 images from response
            if "images" in result:
                images = result["images"]
            elif "outputs" in result:
                images = result["outputs"]
            else:
                # Handle different response formats
                images = [result.get("image", "")]
            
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
        Upscale image using DeepInfra's Real-ESRGAN API
        """
        try:
            payload = {
                "image": image_base64,
                "scale": 2
            }
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            url = f"{self.base_url}/{self.upscale_model}"
            
            logging.info(f"Making upscale request to: {url}")
            
            response = requests.post(url, json=payload, headers=headers, timeout=180)
            
            if response.status_code != 200:
                error_msg = f"Upscale API request failed with status {response.status_code}: {response.text}"
                logging.error(error_msg)
                return {"error": error_msg}
            
            result = response.json()
            
            # Extract upscaled image
            if "image" in result:
                upscaled_image = result["image"]
            elif "output" in result:
                upscaled_image = result["output"]
            else:
                error_msg = "Unexpected response format from upscale API"
                logging.error(error_msg)
                return {"error": error_msg}
            
            return {"image": upscaled_image}
            
        except requests.exceptions.Timeout:
            error_msg = "Upscale request timed out. Please try again."
            logging.error(error_msg)
            return {"error": error_msg}
        
        except requests.exceptions.RequestException as e:
            error_msg = f"Network error during upscale: {str(e)}"
            logging.error(error_msg)
            return {"error": error_msg}
        
        except Exception as e:
            error_msg = f"Unexpected error during upscale: {str(e)}"
            logging.error(error_msg)
            return {"error": error_msg}

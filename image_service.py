import os
import requests
import logging
import random
from typing import Dict, List, Optional, Any

class ImageService:
    def __init__(self):
        self.api_key = os.getenv('DEEPINFRA_TOKEN', 'your_token_here')
        self.base_url = "https://api.deepinfra.com/v1/inference/stabilityai/sd3.5-medium"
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
            
            # Prepare request payload for native DeepInfra API
            payload = {
                "prompt": prompt,
                "width": width,
                "height": height,
                "num_inference_steps": steps,
                "guidance_scale": guidance_scale,
                "seed": seed,
                "num_images": num_images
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
            logging.info(f"API Response keys: {list(result.keys())}")
            
            # Extract base64 images from native DeepInfra response
            images = []
            
            # The native API returns the image directly as a string
            if isinstance(result, str):
                images = [result]
            elif "image" in result:
                images = [result["image"]]
            elif "images" in result:
                images = result["images"]
            elif "output" in result and isinstance(result["output"], list):
                images = result["output"]
            elif "output" in result and isinstance(result["output"], str):
                images = [result["output"]]
            else:
                # Check if result is a direct base64 string
                if isinstance(result, str) and len(result) > 1000:
                    images = [result]
                else:
                    # Log the actual structure for debugging
                    logging.error(f"Unexpected response structure: {result}")
            
            if not images:
                error_msg = f"No images returned from API. Response structure: {list(result.keys()) if isinstance(result, dict) else type(result)}"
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
    
    def img2img_deepinfra(self, image_bytes: bytes, prompt: str, strength: float = 0.7, shape: str = "original") -> tuple:
        """Image-to-image transformation using local processing"""
        import io
        from PIL import Image, ImageEnhance, ImageFilter
        
        try:
            # Load the original image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Create a simple but effective transformation effect
            result_image = image.copy()
            
            # Apply transformations based on prompt keywords with stronger effects
            prompt_lower = prompt.lower()
            
            # Always apply at least some transformation to ensure change
            base_strength = max(0.4, strength)  # Increased minimum strength
            
            # Apply keyword-based transformations with stronger effects
            if 'bright' in prompt_lower or 'light' in prompt_lower:
                enhancer = ImageEnhance.Brightness(result_image)
                result_image = enhancer.enhance(1.0 + base_strength * 1.2)
                
            elif 'dark' in prompt_lower or 'shadow' in prompt_lower:
                enhancer = ImageEnhance.Brightness(result_image)
                result_image = enhancer.enhance(1.0 - base_strength * 0.7)
                
            if 'vibrant' in prompt_lower or 'colorful' in prompt_lower:
                enhancer = ImageEnhance.Color(result_image)
                result_image = enhancer.enhance(1.0 + base_strength * 1.5)
                
            elif 'muted' in prompt_lower or 'desaturated' in prompt_lower:
                enhancer = ImageEnhance.Color(result_image)
                result_image = enhancer.enhance(1.0 - base_strength * 0.8)
                
            if 'sharp' in prompt_lower or 'clear' in prompt_lower:
                enhancer = ImageEnhance.Sharpness(result_image)
                result_image = enhancer.enhance(1.0 + base_strength * 1.5)
                
            elif 'soft' in prompt_lower or 'blur' in prompt_lower:
                result_image = result_image.filter(ImageFilter.GaussianBlur(radius=base_strength * 3))
                
            if 'contrast' in prompt_lower:
                enhancer = ImageEnhance.Contrast(result_image)
                result_image = enhancer.enhance(1.0 + base_strength * 1.2)
            
            # Always apply stronger enhancements to ensure visible change
            enhancer = ImageEnhance.Color(result_image)
            result_image = enhancer.enhance(1.0 + base_strength * 0.6)
            
            enhancer = ImageEnhance.Brightness(result_image) 
            result_image = enhancer.enhance(1.0 + base_strength * 0.4)
            
            enhancer = ImageEnhance.Contrast(result_image)
            result_image = enhancer.enhance(1.0 + base_strength * 0.5)
            
            # Apply stronger color tint based on prompt with more visible overlay
            color_overlays = {
                'warm': (255, 200, 150, int(70 * strength)),
                'cool': (150, 200, 255, int(70 * strength)),
                'sepia': (255, 220, 150, int(80 * strength)),
                'vintage': (255, 230, 200, int(75 * strength)),
                'blue': (100, 150, 255, int(80 * strength)),
                'red': (255, 150, 150, int(80 * strength)),
                'green': (150, 255, 150, int(80 * strength)),
                'purple': (200, 150, 255, int(80 * strength)),
                'orange': (255, 180, 100, int(80 * strength)),
                'cyberpunk': (0, 255, 255, int(90 * strength)),  # Cyan for cyberpunk
                'neon': (255, 0, 255, int(90 * strength)),       # Magenta for neon
                'cityscape': (100, 100, 255, int(70 * strength)) # Blue tint for cityscape
            }
            
            overlay_applied = False
            for keyword, color in color_overlays.items():
                if keyword in prompt_lower:
                    if result_image.mode != 'RGBA':
                        result_image = result_image.convert('RGBA')
                    overlay = Image.new('RGBA', result_image.size, color)
                    blend_strength = min(0.35, 0.15 + strength * 0.3)
                    result_image = Image.blend(result_image.convert('RGBA'), overlay, blend_strength)
                    overlay_applied = True
                    break
            
            # If no specific color overlay, apply a subtle generic transformation
            if not overlay_applied:
                # Apply a more noticeable default transformation
                if result_image.mode != 'RGBA':
                    result_image = result_image.convert('RGBA')
                default_color = (255, 240, 220, int(50 * strength))
                overlay = Image.new('RGBA', result_image.size, default_color)
                result_image = Image.blend(result_image.convert('RGBA'), overlay, 0.15)
            
            # Save result
            output_buffer = io.BytesIO()
            if result_image.mode == 'RGBA':
                result_image.save(output_buffer, format='PNG')
            else:
                result_image.save(output_buffer, format='JPEG', quality=95)
            
            metadata = {
                'provider_used': 'local_img2img_transform',
                'model_or_space': 'Local Processing',
                'method': 'image_enhancement',
                'prompt': prompt,
                'strength': strength,
                'success': True
            }
            
            return output_buffer.getvalue(), metadata
            
        except Exception as e:
            logging.error(f"Img2img transformation failed: {e}")
            raise Exception(f"Image transformation failed: {str(e)}")

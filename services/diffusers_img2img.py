#!/usr/bin/env python3
"""
Enhanced Image-to-Image Transformation Service using Diffusers
High-quality local image transformation with Stable Diffusion models
"""
import os
import logging
import io
import torch
from PIL import Image
from typing import Dict, Any, Optional, Union
import gc

logger = logging.getLogger(__name__)

class DiffusersImg2ImgService:
    """Local diffusers-based image-to-image transformation service"""
    
    def __init__(self):
        self.pipeline = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model_id = "stable-diffusion-v1-5/stable-diffusion-v1-5"
        logger.info(f"DiffusersImg2ImgService initialized with device: {self.device}")
        
    def _ensure_pipeline_loaded(self):
        """Load the diffusers pipeline if not already loaded"""
        if self.pipeline is None:
            try:
                from diffusers import StableDiffusionImg2ImgPipeline
                logger.info(f"Loading Stable Diffusion img2img pipeline: {self.model_id}")
                
                # Load pipeline with optimization for CPU or GPU
                if self.device == "cuda":
                    self.pipeline = StableDiffusionImg2ImgPipeline.from_pretrained(
                        self.model_id,
                        torch_dtype=torch.float16,
                        safety_checker=None,
                        requires_safety_checker=False
                    )
                    self.pipeline = self.pipeline.to(self.device)
                    # Enable memory efficient attention
                    self.pipeline.enable_attention_slicing()
                    self.pipeline.enable_model_cpu_offload()
                else:
                    # CPU optimization
                    self.pipeline = StableDiffusionImg2ImgPipeline.from_pretrained(
                        self.model_id,
                        torch_dtype=torch.float32,
                        safety_checker=None,
                        requires_safety_checker=False
                    )
                    self.pipeline = self.pipeline.to(self.device)
                    
                logger.info("Stable Diffusion img2img pipeline loaded successfully")
                
            except Exception as e:
                logger.error(f"Failed to load diffusers pipeline: {e}")
                raise e
    
    def transform_image(self, 
                       image_bytes: bytes, 
                       prompt: str, 
                       strength: float = 0.7,
                       guidance_scale: float = 7.5,
                       num_inference_steps: int = 20,
                       negative_prompt: str = None) -> Dict[str, Any]:
        """
        Transform image using Stable Diffusion img2img
        
        Args:
            image_bytes: Input image bytes
            prompt: Text prompt for transformation
            strength: How much to transform the image (0.0-1.0)
            guidance_scale: How closely to follow the prompt
            num_inference_steps: Number of denoising steps
            negative_prompt: What to avoid in the image
            
        Returns:
            Dict with success status, image data, and metadata
        """
        try:
            # Ensure pipeline is loaded
            self._ensure_pipeline_loaded()
            
            # Load and prepare input image
            input_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            
            # Optimize image size for diffusion (multiple of 64)
            original_size = input_image.size
            w, h = original_size
            new_w = (w // 64) * 64
            new_h = (h // 64) * 64
            
            if new_w != w or new_h != h:
                input_image = input_image.resize((new_w, new_h), Image.LANCZOS)
                logger.info(f"Resized image from {original_size} to {new_w}x{new_h}")
            
            # Set negative prompt default
            if negative_prompt is None:
                negative_prompt = "blurry, low quality, distorted, deformed, ugly, bad anatomy"
            
            # Generate transformation
            logger.info(f"Generating img2img transformation with prompt: '{prompt[:50]}...'")
            
            # Generate with optimized settings
            with torch.inference_mode():
                result = self.pipeline(
                    prompt=prompt,
                    image=input_image,
                    strength=strength,
                    guidance_scale=guidance_scale,
                    num_inference_steps=num_inference_steps,
                    negative_prompt=negative_prompt,
                    generator=torch.Generator(device=self.device).manual_seed(42)
                )
                
                # Get generated image
                generated_image = result.images[0]
                
                # Convert to bytes
                output_buffer = io.BytesIO()
                generated_image.save(output_buffer, format='PNG', optimize=True)
                output_bytes = output_buffer.getvalue()
                
                # Clear GPU memory
                if self.device == "cuda":
                    torch.cuda.empty_cache()
                    gc.collect()
                
                return {
                    "success": True,
                    "image_data": output_bytes,
                    "metadata": {
                        "model": self.model_id,
                        "device": self.device,
                        "prompt": prompt,
                        "negative_prompt": negative_prompt,
                        "strength": strength,
                        "guidance_scale": guidance_scale,
                        "num_inference_steps": num_inference_steps,
                        "input_size": original_size,
                        "output_size": (new_w, new_h),
                        "provider": "local_diffusers"
                    }
                }
                
        except Exception as e:
            logger.error(f"Diffusers img2img transformation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "local_diffusers"
            }
    
    def is_available(self) -> bool:
        """Check if the diffusers service is available"""
        try:
            import diffusers
            import transformers
            return True
        except ImportError as e:
            logger.warning(f"Diffusers dependencies not available: {e}")
            return False
    
    def cleanup(self):
        """Clean up GPU memory and pipeline"""
        if self.pipeline is not None:
            del self.pipeline
            self.pipeline = None
            
        if self.device == "cuda":
            torch.cuda.empty_cache()
            gc.collect()
            
        logger.info("DiffusersImg2ImgService cleaned up")

# Global instance
_diffusers_service = None

def get_diffusers_img2img_service() -> DiffusersImg2ImgService:
    """Get or create the global diffusers img2img service instance"""
    global _diffusers_service
    if _diffusers_service is None:
        _diffusers_service = DiffusersImg2ImgService()
    return _diffusers_service

def diffusers_img2img_transform(image_bytes: bytes, 
                               prompt: str, 
                               strength: float = 0.7,
                               **kwargs) -> Dict[str, Any]:
    """
    Convenient function for image-to-image transformation using diffusers
    
    Args:
        image_bytes: Input image bytes
        prompt: Text prompt for transformation
        strength: Transformation strength (0.0-1.0)
        **kwargs: Additional parameters for the pipeline
        
    Returns:
        Dict with success status, image data, and metadata
    """
    service = get_diffusers_img2img_service()
    
    if not service.is_available():
        return {
            "success": False,
            "error": "Diffusers dependencies not available",
            "provider": "local_diffusers"
        }
    
    return service.transform_image(image_bytes, prompt, strength, **kwargs)

if __name__ == "__main__":
    # Test the service
    logging.basicConfig(level=logging.INFO)
    service = DiffusersImg2ImgService()
    print(f"Diffusers available: {service.is_available()}")
    print(f"Device: {service.device}")
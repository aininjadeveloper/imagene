"""
AI-powered image upscaling service using HuggingFace endpoints
"""
import os
import base64
import logging
from typing import Dict, Any, Tuple
from PIL import Image
import io
import time

from providers.hf_endpoint import HuggingFaceEndpoint

logger = logging.getLogger(__name__)

class UpscaleService:
    """AI upscaling service using Real-ESRGAN and SwinIR"""
    
    def __init__(self):
        self.hf_provider = HuggingFaceEndpoint()
        self.realesrgan_endpoint = os.environ.get("HF_REAL_ESRGAN_ENDPOINT", "")
        self.swinir_endpoint = os.environ.get("HF_SWINIR_ENDPOINT", "")
    
    def upscale_via_hf(self, img_bytes: bytes, scale: int = 2, provider: str = "realesrgan") -> Tuple[bytes, Dict[str, Any]]:
        """
        Upscale image using HuggingFace endpoints
        
        Args:
            img_bytes: Input image bytes
            scale: Upscale factor (2 or 4)
            provider: "realesrgan" or "swinir"
        
        Returns:
            Tuple[bytes, dict]: Upscaled image bytes and metadata
        """
        start_time = time.time()
        
        try:
            # Validate scale
            if scale not in [2, 4]:
                raise ValueError(f"Invalid scale {scale}. Must be 2 or 4")
            
            # Load and get original dimensions
            original_image = Image.open(io.BytesIO(img_bytes))
            orig_w, orig_h = original_image.size
            
            # Convert to base64
            if original_image.mode != 'RGB':
                original_image = original_image.convert('RGB')
            
            buffer = io.BytesIO()
            original_image.save(buffer, format='PNG')
            b64_image = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            # Choose endpoint and prepare parameters
            if provider == "realesrgan":
                if not self.realesrgan_endpoint:
                    raise Exception("Real-ESRGAN endpoint not configured. Please set HF_REAL_ESRGAN_ENDPOINT")
                
                endpoint_url = self.realesrgan_endpoint
                extra_params = {"scale": scale}
                
            elif provider == "swinir":
                if not self.swinir_endpoint:
                    raise Exception("SwinIR endpoint not configured. Please set HF_SWINIR_ENDPOINT")
                
                endpoint_url = self.swinir_endpoint
                extra_params = {
                    "task": "real_sr",
                    "scale": scale
                }
            else:
                raise ValueError(f"Unknown provider: {provider}. Must be 'realesrgan' or 'swinir'")
            
            logger.info(f"Upscaling {orig_w}x{orig_h} image with {provider} (scale {scale}x)")
            
            # Call HuggingFace endpoint
            result_bytes = self.hf_provider.post_image(
                endpoint_url=endpoint_url,
                b64_image=b64_image,
                extra=extra_params
            )
            
            # Verify output dimensions
            result_image = Image.open(io.BytesIO(result_bytes))
            new_w, new_h = result_image.size
            
            # Convert to PNG for consistency
            if result_image.mode != 'RGB':
                result_image = result_image.convert('RGB')
            
            output_buffer = io.BytesIO()
            result_image.save(output_buffer, format='PNG', optimize=True)
            final_bytes = output_buffer.getvalue()
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            metadata = {
                "orig_w": orig_w,
                "orig_h": orig_h,
                "new_w": new_w,
                "new_h": new_h,
                "provider": provider,
                "scale": scale,
                "duration_ms": duration_ms,
                "file_size_kb": len(final_bytes) // 1024
            }
            
            logger.info(f"Upscaling completed: {orig_w}x{orig_h} → {new_w}x{new_h} in {duration_ms}ms")
            
            return final_bytes, metadata
            
        except Exception as e:
            logger.error(f"Upscaling failed: {e}")
            raise Exception(f"Upscaling error with {provider}: {str(e)}")
    
    def is_available(self, provider: str = "realesrgan") -> bool:
        """Check if upscaling is available for the given provider"""
        if not self.hf_provider.is_available():
            return False
        
        if provider == "realesrgan":
            return bool(self.realesrgan_endpoint)
        elif provider == "swinir":
            return bool(self.swinir_endpoint)
        
        return False
    
    def get_available_providers(self) -> list:
        """Get list of available upscaling providers"""
        providers = []
        if self.is_available("realesrgan"):
            providers.append("realesrgan")
        if self.is_available("swinir"):
            providers.append("swinir")
        return providers
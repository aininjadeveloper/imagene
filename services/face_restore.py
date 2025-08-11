"""
Face restoration service using GFPGAN via HuggingFace endpoints
"""
import os
import base64
import logging
from typing import Dict, Any
from PIL import Image
import io
import time

from providers.hf_endpoint import HuggingFaceEndpoint

logger = logging.getLogger(__name__)

class FaceRestoreService:
    """Face restoration using GFPGAN"""
    
    def __init__(self):
        self.hf_provider = HuggingFaceEndpoint()
        self.gfpgan_endpoint = os.environ.get("HF_GFPGAN_ENDPOINT", "")
    
    def restore_faces(self, img_bytes: bytes, version: str = "1.4") -> bytes:
        """
        Restore faces in image using GFPGAN
        
        Args:
            img_bytes: Input image bytes
            version: GFPGAN version (default "1.4")
        
        Returns:
            bytes: Image with restored faces
        """
        start_time = time.time()
        
        try:
            if not self.gfpgan_endpoint:
                raise Exception("GFPGAN endpoint not configured. Please set HF_GFPGAN_ENDPOINT")
            
            # Load image and convert to base64
            image = Image.open(io.BytesIO(img_bytes))
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            buffer = io.BytesIO()
            image.save(buffer, format='PNG')
            b64_image = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            logger.info(f"Restoring faces with GFPGAN v{version}")
            
            # Call GFPGAN endpoint
            extra_params = {
                "version": version,
                "scale": 1  # Don't change scale, just restore
            }
            
            result_bytes = self.hf_provider.post_image(
                endpoint_url=self.gfpgan_endpoint,
                b64_image=b64_image,
                extra=extra_params
            )
            
            # Ensure PNG format
            result_image = Image.open(io.BytesIO(result_bytes))
            if result_image.mode != 'RGB':
                result_image = result_image.convert('RGB')
            
            output_buffer = io.BytesIO()
            result_image.save(output_buffer, format='PNG', optimize=True)
            
            duration_ms = int((time.time() - start_time) * 1000)
            logger.info(f"Face restoration completed in {duration_ms}ms")
            
            return output_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Face restoration failed: {e}")
            raise Exception(f"Face restoration error: {str(e)}")
    
    def is_available(self) -> bool:
        """Check if face restoration is available"""
        return bool(self.hf_provider.is_available() and self.gfpgan_endpoint)
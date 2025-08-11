"""
Simple, reliable HuggingFace Spaces implementations
Uses basic, well-tested spaces with minimal parameters
"""
import os
import requests
import tempfile
import logging
from typing import Dict, Any, Optional
from gradio_client import Client, file
from .deepinfra import ProviderError

logger = logging.getLogger(__name__)

class SimpleSpacesClient:
    """Simple HuggingFace Spaces client with proven models"""
    
    def __init__(self):
        self.hf_token = os.environ.get('HF_AUTH')
        
    def _get_client(self, space_id: str) -> Client:
        """Get client for the given space"""
        try:
            if self.hf_token:
                client = Client(space_id, hf_token=self.hf_token)
            else:
                client = Client(space_id)
            logger.info(f"Connected to Space: {space_id}")
            return client
        except Exception as e:
            raise ProviderError(503, f"Failed to connect to space {space_id}: {e}")
    
    def _bytes_to_tempfile(self, image_bytes: bytes, suffix='.png') -> str:
        """Convert bytes to temporary file"""
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(image_bytes)
            return tmp.name
    
    def _extract_result(self, result: Any) -> bytes:
        """Extract bytes from Space result"""
        if isinstance(result, str) and os.path.exists(result):
            with open(result, 'rb') as f:
                return f.read()
        elif isinstance(result, (list, tuple)) and len(result) > 0:
            # Take first result that's a file
            for item in result:
                if isinstance(item, str) and os.path.exists(item):
                    with open(item, 'rb') as f:
                        return f.read()
        
        raise ProviderError(422, f"Could not extract bytes from result: {type(result)}")
    
    def remove_bg(self, image_bytes: bytes) -> bytes:
        """Background removal using working space"""
        # Try multiple reliable background removal spaces
        spaces_to_try = [
            "not-lain/background-removal",
            "ECCV2022/dis-background-removal", 
            "Xenova/remove-background-web"
        ]
        
        for space_id in spaces_to_try:
            try:
                client = self._get_client(space_id)
                temp_file = self._bytes_to_tempfile(image_bytes)
                
                try:
                    result = client.predict(file(temp_file))
                    return self._extract_result(result)
                finally:
                    try:
                        os.unlink(temp_file)
                    except OSError:
                        pass
            except Exception as e:
                logger.warning(f"Space {space_id} failed: {e}")
                continue
        
        raise ProviderError(503, "All background removal spaces failed")
    
    def enhance(self, image_bytes: bytes, scale: int = 2) -> bytes:
        """Image enhancement using working spaces"""
        # Try multiple reliable enhancement spaces
        spaces_to_try = [
            "doevent/Face-Real-ESRGAN",
            "Nick088/Real-ESRGAN_Pytorch",
            "akhaliq/Real-ESRGAN"
        ]
        
        for space_id in spaces_to_try:
            try:
                client = self._get_client(space_id)
                temp_file = self._bytes_to_tempfile(image_bytes)
                
                try:
                    if "esrgan" in space_id.lower():
                        result = client.predict(file(temp_file), scale)
                    else:
                        result = client.predict(file(temp_file))
                    return self._extract_result(result)
                finally:
                    try:
                        os.unlink(temp_file)
                    except OSError:
                        pass
            except Exception as e:
                logger.warning(f"Space {space_id} failed: {e}")
                continue
        
        raise ProviderError(503, "All enhancement spaces failed")
    
    def img2img(self, image_bytes: bytes, prompt: str, strength: float = 0.7) -> bytes:
        """Image-to-image using working spaces"""
        # Try multiple reliable img2img spaces
        spaces_to_try = [
            "stabilityai/stable-diffusion",
            "diffusers/stable-diffusion-xl-inpainting",
            "akhaliq/stable-diffusion-2-img2img"
        ]
        
        for space_id in spaces_to_try:
            try:
                client = self._get_client(space_id)
                temp_file = self._bytes_to_tempfile(image_bytes)
                
                try:
                    result = client.predict(
                        file(temp_file),  # input_image
                        prompt,           # prompt
                        strength          # strength
                    )
                    return self._extract_result(result)
                finally:
                    try:
                        os.unlink(temp_file)
                    except OSError:
                        pass
            except Exception as e:
                logger.warning(f"Space {space_id} failed: {e}")
                continue
        
        raise ProviderError(503, "All img2img spaces failed")
    
    def inpaint(self, image_bytes: bytes, mask_bytes: bytes, prompt: str) -> bytes:
        """Inpainting using working spaces"""
        # Try multiple reliable inpainting spaces
        spaces_to_try = [
            "diffusers/stable-diffusion-xl-inpainting",
            "stabilityai/stable-diffusion",
            "multimodalart/stable-diffusion-inpainting"
        ]
        
        for space_id in spaces_to_try:
            try:
                client = self._get_client(space_id)
                image_file = self._bytes_to_tempfile(image_bytes)
                mask_file = self._bytes_to_tempfile(mask_bytes)
                
                try:
                    result = client.predict(
                        file(image_file),  # input_image
                        file(mask_file),   # mask_image  
                        prompt             # prompt
                    )
                    return self._extract_result(result)
                finally:
                    try:
                        os.unlink(image_file)
                        os.unlink(mask_file)
                    except OSError:
                        pass
            except Exception as e:
                logger.warning(f"Space {space_id} failed: {e}")
                continue
        
        raise ProviderError(503, "All inpainting spaces failed")

# Global instance
simple_spaces_client = SimpleSpacesClient()
"""
Hugging Face Spaces integration service
Provides background removal, image enhancement, and face restoration
"""

import os
import logging
import tempfile
import base64
import requests
from typing import Dict, Any, Optional
from io import BytesIO
from PIL import Image

logger = logging.getLogger(__name__)

class HFSpacesService:
    """Service for interacting with Hugging Face Spaces"""
    
    def __init__(self):
        self.hf_token = os.getenv('HF_TOKEN')
        self.bg_space = os.getenv('HF_SPACE_BG', 'not-lain/background-removal')
        self.enhance_space = os.getenv('HF_SPACE_ENHANCE', 'finegrain/finegrain-image-enhancer')
        self.face_space = os.getenv('HF_SPACE_FACE', 'sczhou/CodeFormer')
        
        # Lazy-loaded clients
        self._bg_client = None
        self._enhance_client = None
        self._face_client = None
        
        # API names (detected on first use)
        self._bg_api_name = "/image"  # for background removal
        self._enhance_api_name = "/process"  # for enhancement  
        self._face_api_name = "/predict"  # for face restoration
        
        # Validation limits
        self.max_file_size = 15 * 1024 * 1024  # 15 MB
        self.allowed_types = {'png', 'jpg', 'jpeg', 'webp'}
        self.timeout = 60
    
    def _get_client(self, space_name: str):
        """Get or create Gradio client for a space"""
        try:
            from gradio_client import Client
            return Client(space_name, hf_token=self.hf_token or None)
        except Exception as e:
            logger.warning(f"Failed to create client for {space_name}: {e}")
            return None
    
    def _detect_api_name(self, client) -> str:
        """Detect the API name for a client"""
        try:
            if client:
                api_info = client.view_api()
                # Look for common API names
                if hasattr(api_info, 'named_endpoints'):
                    endpoints = list(api_info.named_endpoints.keys())
                    if '/predict' in endpoints:
                        return '/predict'
                    elif endpoints:
                        return endpoints[0]
        except Exception as e:
            logger.debug(f"Could not detect API name: {e}")
        return '/predict'  # Default fallback
    
    def _validate_image(self, image_bytes: bytes) -> Dict[str, Any]:
        """Validate image file"""
        if len(image_bytes) > self.max_file_size:
            return {
                "ok": False,
                "code": "FILE_TOO_LARGE",
                "message": f"File too large. Max size is {self.max_file_size // (1024*1024)} MB."
            }
        
        try:
            # Check if it's a valid image
            with Image.open(BytesIO(image_bytes)) as img:
                format_lower = img.format.lower() if img.format else 'unknown'
                if format_lower not in self.allowed_types:
                    return {
                        "ok": False,
                        "code": "INVALID_FORMAT",
                        "message": "Image format not supported. Use PNG, JPG, JPEG, or WEBP."
                    }
        except Exception:
            return {
                "ok": False,
                "code": "INVALID_IMAGE",
                "message": "Invalid image file."
            }
        
        return {"ok": True}
    
    def _process_space_result(self, result, expected_format='png') -> bytes:
        """Process result from Hugging Face Space"""
        try:
            # Handle different result formats
            if isinstance(result, str):
                # Could be a file path or URL
                if result.startswith('http'):
                    # Download from URL
                    response = requests.get(result, timeout=120)
                    response.raise_for_status()
                    return response.content
                elif os.path.exists(result):
                    # Local file path
                    with open(result, 'rb') as f:
                        return f.read()
            elif isinstance(result, (list, tuple)) and len(result) > 0:
                # Handle tuple/list results
                return self._process_space_result(result[0], expected_format)
            elif hasattr(result, 'read'):
                # File-like object
                return result.read()
            
            raise ValueError("Unknown result format")
            
        except Exception as e:
            logger.error(f"Failed to process space result: {e}")
            raise
    
    def remove_bg(self, image_bytes: bytes) -> Dict[str, Any]:
        """Remove background using HF Space"""
        try:
            # Validate input
            validation = self._validate_image(image_bytes)
            if not validation["ok"]:
                return validation
            
            # Get or create client
            if not self._bg_client:
                self._bg_client = self._get_client(self.bg_space)
                if not self._bg_client:
                    return {
                        "ok": False,
                        "code": "SERVICE_UNAVAILABLE",
                        "message": "Background removal service is currently unavailable."
                    }
                self._bg_api_name = self._detect_api_name(self._bg_client)
            
            # Save image to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as temp_file:
                temp_file.write(image_bytes)
                temp_path = temp_file.name
            
            try:
                from gradio_client import handle_file
                
                # Call the space with retry logic
                for attempt in range(2):
                    try:
                        result = self._bg_client.predict(
                            image=handle_file(temp_path),
                            api_name=self._bg_api_name
                        )
                        
                        # Process result
                        result_bytes = self._process_space_result(result, 'png')
                        
                        # Ensure PNG format for transparency
                        with Image.open(BytesIO(result_bytes)) as img:
                            if img.mode != 'RGBA':
                                img = img.convert('RGBA')
                            
                            output_buffer = BytesIO()
                            img.save(output_buffer, format='PNG')
                            final_bytes = output_buffer.getvalue()
                        
                        return {
                            "ok": True,
                            "format": "base64",
                            "mime": "image/png",
                            "data": base64.b64encode(final_bytes).decode('utf-8')
                        }
                        
                    except Exception as e:
                        if attempt == 0:
                            logger.warning(f"Background removal attempt {attempt + 1} failed: {e}")
                            continue
                        raise
                
            finally:
                # Clean up temp file
                try:
                    os.unlink(temp_path)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Background removal failed: {e}")
            if "queue" in str(e).lower() or "busy" in str(e).lower():
                return {
                    "ok": False,
                    "code": "SERVICE_BUSY",
                    "message": "Service busy. Please try again in a moment."
                }
            elif "token" in str(e).lower() and "unauthorized" in str(e).lower():
                return {
                    "ok": False,
                    "code": "UNAUTHORIZED",
                    "message": "This Space requires an HF token. Set HF_TOKEN."
                }
            else:
                return {
                    "ok": False,
                    "code": "PROCESSING_ERROR",
                    "message": "Background removal failed. Please try again."
                }
    
    def enhance(self, image_bytes: bytes) -> Dict[str, Any]:
        """Enhance image using HF Space"""
        try:
            # Validate input
            validation = self._validate_image(image_bytes)
            if not validation["ok"]:
                return validation
            
            # Get or create client
            if not self._enhance_client:
                self._enhance_client = self._get_client(self.enhance_space)
                if not self._enhance_client:
                    return {
                        "ok": False,
                        "code": "SERVICE_UNAVAILABLE",
                        "message": "Image enhancement service is currently unavailable."
                    }
                self._enhance_api_name = self._detect_api_name(self._enhance_client)
            
            # Save image to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as temp_file:
                temp_file.write(image_bytes)
                temp_path = temp_file.name
            
            try:
                from gradio_client import handle_file
                
                # Call the space with retry logic
                for attempt in range(2):
                    try:
                        # Enhancement space requires additional parameters
                        result = self._enhance_client.predict(
                            input_image=handle_file(temp_path),
                            prompt="enhance image quality, sharp details, professional photo",
                            negative_prompt="blurry, low quality, artifacts, noise",
                            api_name=self._enhance_api_name
                        )
                        
                        # Process result
                        result_bytes = self._process_space_result(result, 'jpg')
                        
                        # Determine output format
                        with Image.open(BytesIO(result_bytes)) as img:
                            # Keep original format preference
                            format_type = 'PNG' if img.mode == 'RGBA' else 'JPEG'
                            mime_type = 'image/png' if format_type == 'PNG' else 'image/jpeg'
                            
                            output_buffer = BytesIO()
                            img.save(output_buffer, format=format_type, quality=95)
                            final_bytes = output_buffer.getvalue()
                        
                        return {
                            "ok": True,
                            "format": "base64",
                            "mime": mime_type,
                            "data": base64.b64encode(final_bytes).decode('utf-8')
                        }
                        
                    except Exception as e:
                        if attempt == 0:
                            logger.warning(f"Enhancement attempt {attempt + 1} failed: {e}")
                            continue
                        raise
                
            finally:
                # Clean up temp file
                try:
                    os.unlink(temp_path)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Image enhancement failed: {e}")
            if "queue" in str(e).lower() or "busy" in str(e).lower():
                return {
                    "ok": False,
                    "code": "SERVICE_BUSY",
                    "message": "Service busy. Please try again in a moment."
                }
            elif "token" in str(e).lower() and "unauthorized" in str(e).lower():
                return {
                    "ok": False,
                    "code": "UNAUTHORIZED",
                    "message": "This Space requires an HF token. Set HF_TOKEN."
                }
            else:
                return {
                    "ok": False,
                    "code": "PROCESSING_ERROR",
                    "message": "Image enhancement failed. Please try again."
                }
    
    def face_restore(self, image_bytes: bytes) -> Dict[str, Any]:
        """Restore faces using HF Space"""
        try:
            # Validate input
            validation = self._validate_image(image_bytes)
            if not validation["ok"]:
                return validation
            
            # Get or create client
            if not self._face_client:
                self._face_client = self._get_client(self.face_space)
                if not self._face_client:
                    return {
                        "ok": False,
                        "code": "SERVICE_UNAVAILABLE",
                        "message": "Face restoration service is currently unavailable."
                    }
                self._face_api_name = self._detect_api_name(self._face_client)
            
            # Save image to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as temp_file:
                temp_file.write(image_bytes)
                temp_path = temp_file.name
            
            try:
                from gradio_client import handle_file
                
                # Call the space with retry logic
                for attempt in range(2):
                    try:
                        result = self._face_client.predict(
                            image=handle_file(temp_path),
                            api_name=self._face_api_name
                        )
                        
                        # Process result
                        result_bytes = self._process_space_result(result, 'jpg')
                        
                        # Ensure proper format
                        with Image.open(BytesIO(result_bytes)) as img:
                            output_buffer = BytesIO()
                            img.save(output_buffer, format='JPEG', quality=95)
                            final_bytes = output_buffer.getvalue()
                        
                        return {
                            "ok": True,
                            "format": "base64",
                            "mime": "image/jpeg",
                            "data": base64.b64encode(final_bytes).decode('utf-8')
                        }
                        
                    except Exception as e:
                        if attempt == 0:
                            logger.warning(f"Face restoration attempt {attempt + 1} failed: {e}")
                            continue
                        raise
                
            finally:
                # Clean up temp file
                try:
                    os.unlink(temp_path)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Face restoration failed: {e}")
            if "queue" in str(e).lower() or "busy" in str(e).lower():
                return {
                    "ok": False,
                    "code": "SERVICE_BUSY",
                    "message": "Service busy. Please try again in a moment."
                }
            elif "token" in str(e).lower() and "unauthorized" in str(e).lower():
                return {
                    "ok": False,
                    "code": "UNAUTHORIZED",
                    "message": "This Space requires an HF token. Set HF_TOKEN."
                }
            else:
                return {
                    "ok": False,
                    "code": "PROCESSING_ERROR",
                    "message": "Face restoration failed. Please try again."
                }
    
    def get_status(self) -> Dict[str, Any]:
        """Get status of all HF Spaces"""
        status = {
            "background_removal": {
                "space": self.bg_space,
                "configured": False,
                "api_name": "/predict"
            },
            "enhancement": {
                "space": self.enhance_space,
                "configured": False,
                "api_name": "/predict"
            },
            "face_restoration": {
                "space": self.face_space,
                "configured": False,
                "api_name": "/predict"
            }
        }
        
        # Test background removal
        try:
            if not self._bg_client:
                self._bg_client = self._get_client(self.bg_space)
            if self._bg_client:
                status["background_removal"]["configured"] = True
                status["background_removal"]["api_name"] = self._detect_api_name(self._bg_client)
        except:
            pass
        
        # Test enhancement
        try:
            if not self._enhance_client:
                self._enhance_client = self._get_client(self.enhance_space)
            if self._enhance_client:
                status["enhancement"]["configured"] = True
                status["enhancement"]["api_name"] = self._detect_api_name(self._enhance_client)
        except:
            pass
        
        # Test face restoration
        try:
            if not self._face_client:
                self._face_client = self._get_client(self.face_space)
            if self._face_client:
                status["face_restoration"]["configured"] = True
                status["face_restoration"]["api_name"] = self._detect_api_name(self._face_client)
        except:
            pass
        
        return status

# Global service instance
hf_service = HFSpacesService()
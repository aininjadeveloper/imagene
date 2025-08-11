"""
HuggingFace Inference Endpoints provider for AI image processing
"""
import requests
import base64
import json
import logging
from typing import Dict, Any, Optional
import os

logger = logging.getLogger(__name__)

class HuggingFaceEndpoint:
    """Provider for HuggingFace Inference Endpoints"""
    
    def __init__(self):
        self.auth_header = os.environ.get("HF_AUTH", "")
        if not self.auth_header.startswith("Bearer "):
            self.auth_header = f"Bearer {self.auth_header}" if self.auth_header else ""
    
    def post_image(self, endpoint_url: str, b64_image: str, extra: Dict[str, Any] = None) -> bytes:
        """
        Post image to HuggingFace endpoint and return processed image bytes
        
        Args:
            endpoint_url: HF endpoint URL
            b64_image: Base64 encoded image
            extra: Additional parameters for the request
        
        Returns:
            bytes: Processed image data
        """
        try:
            # Prepare headers
            headers = {
                "Content-Type": "application/json"
            }
            
            if self.auth_header:
                headers["Authorization"] = self.auth_header
            
            # Prepare payload
            payload = {
                "inputs": {
                    "image": f"data:image/png;base64,{b64_image}"
                }
            }
            
            # Add extra parameters
            if extra:
                payload["inputs"].update(extra)
            
            logger.info(f"Calling HF endpoint: {endpoint_url}")
            logger.debug(f"Payload keys: {list(payload['inputs'].keys())}")
            
            # Make request
            response = requests.post(
                endpoint_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code != 200:
                error_msg = f"HF endpoint error {response.status_code}: {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            # Handle different response formats
            content_type = response.headers.get('content-type', '')
            
            if 'application/json' in content_type:
                # JSON response with base64 image
                result = response.json()
                
                # Handle different JSON formats
                if 'image' in result:
                    # Format: {"image": "data:image/png;base64,..."}
                    image_data = result['image']
                elif 'images' in result and isinstance(result['images'], list):
                    # Format: {"images": ["data:image/png;base64,..."]}
                    image_data = result['images'][0]
                else:
                    raise Exception(f"Unexpected JSON response format: {list(result.keys())}")
                
                # Extract base64 data
                if image_data.startswith('data:image/'):
                    # Remove data URL prefix
                    b64_data = image_data.split(',', 1)[1]
                else:
                    b64_data = image_data
                
                return base64.b64decode(b64_data)
            
            elif 'image/' in content_type:
                # Direct image bytes
                return response.content
            
            else:
                raise Exception(f"Unexpected content type: {content_type}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error: {e}")
            raise Exception(f"Network error: {str(e)}")
        except Exception as e:
            logger.error(f"HF endpoint error: {e}")
            raise Exception(f"Processing error: {str(e)}")
    
    def is_available(self) -> bool:
        """Check if HF auth is configured"""
        return bool(self.auth_header and self.auth_header != "Bearer ")
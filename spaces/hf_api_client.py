"""
Direct HuggingFace API client for Spaces
Uses HuggingFace API endpoints with Bearer token authentication
"""
import os
import requests
import tempfile
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class HFAPIError(Exception):
    """Raised when HuggingFace API call fails"""
    pass

class HFAPIClient:
    """Direct HuggingFace API client with authentication"""
    
    def __init__(self):
        self.hf_token = os.environ.get('HF_AUTH')
        if self.hf_token:
            logger.info("HF_AUTH token found - API calls enabled")
        else:
            logger.warning("HF_AUTH token not found - API calls may fail")
        
        self.base_headers = {
            "Authorization": f"Bearer {self.hf_token}" if self.hf_token else "",
        }
    
    def call_space_api(self, space_id: str, files: Dict[str, bytes], data: Dict[str, Any] = None) -> bytes:
        """Call HuggingFace Space API directly"""
        # Convert space_id format (user/space) to API URL
        api_url = f"https://api-inference.huggingface.co/models/{space_id}"
        
        logger.info(f"Calling HF API: {api_url}")
        
        # Prepare files for multipart upload
        files_payload = {}
        for key, file_bytes in files.items():
            files_payload[key] = ('image.png', file_bytes, 'image/png')
        
        # Prepare headers for multipart request (don't set Content-Type for multipart)
        headers = {"Authorization": f"Bearer {self.hf_token}"} if self.hf_token else {}
        
        try:
            response = requests.post(
                api_url,
                files=files_payload,
                data=data or {},
                headers=headers,
                timeout=120
            )
            
            if response.status_code == 200:
                return response.content
            elif response.status_code == 503:
                raise HFAPIError(f"Model {space_id} is currently loading. Please try again in a moment.")
            elif response.status_code == 401:
                raise HFAPIError(f"Authentication failed. Please check your HF_AUTH token.")
            elif response.status_code == 429:
                raise HFAPIError(f"Rate limit exceeded. Please try again later.")
            else:
                error_text = response.text[:200] if response.text else "Unknown error"
                raise HFAPIError(f"API call failed (status {response.status_code}): {error_text}")
                
        except requests.exceptions.Timeout:
            raise HFAPIError(f"Request to {space_id} timed out")
        except requests.exceptions.RequestException as e:
            raise HFAPIError(f"Network error calling {space_id}: {str(e)}")

# Global instance
hf_api_client = HFAPIClient()
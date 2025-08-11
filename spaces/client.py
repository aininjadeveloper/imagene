"""
Simplified HuggingFace Spaces client wrapper
Handles direct calls with minimal retry logic to avoid worker timeouts
"""
import os
import time
import logging
import tempfile
from typing import Dict, Any, Optional
from gradio_client import Client
from io import BytesIO
from PIL import Image

logger = logging.getLogger(__name__)

class SpaceError(Exception):
    """Raised when a Space call fails"""
    pass

def create_temp_file(file_bytes: bytes, suffix: str = '.png') -> str:
    """Create a temporary file from bytes"""
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_file.write(file_bytes)
    temp_file.close()
    return temp_file.name

class SpaceCaller:
    """Simplified wrapper around gradio_client.Client"""
    
    def __init__(self):
        self.timeout = 30  # 30 second timeout to avoid worker issues
        self._clients = {}  # Cache clients
    
    def _find_best_function(self, api_info, kwargs):
        """Find the best function based on parameter matching"""
        endpoints = api_info.get('named_endpoints', {})
        
        # Look for functions that accept our parameters
        best_score = 0
        best_fn = 0
        
        for endpoint_name, endpoint_info in endpoints.items():
            parameters = endpoint_info.get('parameters', [])
            fn_index = endpoint_info.get('fn_index', 0)
            
            # Score based on parameter matches
            score = 0
            param_names = [p.get('label', '').lower() for p in parameters]
            
            for key in kwargs.keys():
                if any(key.lower() in param.lower() or param.lower() in key.lower() 
                       for param in param_names):
                    score += 1
            
            # Special scoring for common patterns
            if 'image' in kwargs and 'mask' in kwargs:
                # Inpainting - prefer functions with both image and mask
                if any('image' in p for p in param_names) and any('mask' in p for p in param_names):
                    score += 10
            
            if score > best_score:
                best_score = score
                best_fn = fn_index
                
        logger.info(f"Selected function {best_fn} with score {best_score}")
        return best_fn
    
    def call(self, space_id: str, **kwargs) -> bytes:
        """Call a Gradio Space and return the result as bytes"""
        logger.info(f"Calling space {space_id}")
        
        # Convert bytes to temp files for Gradio
        temp_files = []
        call_args = []
        
        try:
            # Create client
            client = Client(space_id)
            
            # Prepare arguments - simple approach, just pass files in order
            for key, value in kwargs.items():
                if isinstance(value, bytes):
                    temp_path = create_temp_file(value)
                    temp_files.append(temp_path)
                    call_args.append(temp_path)
                else:
                    call_args.append(value)
            
            # Discover API and make the call
            api_info = client.view_api()
            logger.debug(f"API info for {space_id}: {api_info}")
            
            # Find the best matching function
            fn_index = self._find_best_function(api_info, kwargs)
            
            # Make the call using function index instead of api_name
            result = client.predict(*call_args, fn_index=fn_index)
            
            logger.info(f"Space {space_id} returned result type: {type(result)}")
            
            # Handle different return types
            if isinstance(result, str) and os.path.exists(result):
                with open(result, 'rb') as f:
                    return f.read()
            elif isinstance(result, (list, tuple)) and len(result) > 0:
                # Try first element if it's a file path
                first_result = result[0]
                if isinstance(first_result, str) and os.path.exists(first_result):
                    with open(first_result, 'rb') as f:
                        return f.read()
            
            # Fallback - if we get here, try to handle the result as an image
            raise ValueError(f"Unexpected result from space {space_id}: {type(result)}")
            
        except Exception as e:
            logger.error(f"Space {space_id} failed: {e}")
            
            # Convert common gradio errors to user-friendly messages
            if "AppError" in str(e):
                raise SpaceError(f"Space {space_id} is currently unavailable. This usually happens when the Space is sleeping or overloaded. Please try again in a moment.")
            elif "queue" in str(e).lower():
                raise SpaceError(f"Space {space_id} is busy. Please try again in a moment.")
            elif "timeout" in str(e).lower():
                raise SpaceError(f"Space {space_id} timed out. Please try again.")
            else:
                raise SpaceError(f"Space {space_id} error: {str(e)}")
            
        finally:
            # Clean up temp files
            for temp_file in temp_files:
                try:
                    os.unlink(temp_file)
                except OSError:
                    pass

# Global instance
space_caller = SpaceCaller()
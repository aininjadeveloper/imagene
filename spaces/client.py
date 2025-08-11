"""
HuggingFace Spaces client wrapper with gradio_client
Handles lazy loading, retries, and response normalization
"""
import os
import time
import logging
import tempfile
import requests
from typing import Dict, Any, Optional, Union
from gradio_client import Client
from io import BytesIO
from PIL import Image

logger = logging.getLogger(__name__)

class SpaceCaller:
    """Wrapper around gradio_client.Client with caching and retry logic"""
    
    def __init__(self):
        self._clients: Dict[str, Client] = {}
        self.max_retries = 3
        self.retry_delay = 10  # Start with 10 seconds
        self.max_wait = 60     # Maximum wait time
    
    def _get_client(self, space_id: str) -> Client:
        """Get or create a cached client for the space"""
        if space_id not in self._clients:
            logger.info(f"Creating new client for space: {space_id}")
            self._clients[space_id] = Client(space_id)
        return self._clients[space_id]
    
    def _find_matching_function(self, client: Client, **kwargs) -> Optional[int]:
        """Find function index that matches the provided kwargs"""
        try:
            api_info = client.view_api()
            logger.debug(f"API info for space: {api_info}")
            
            # Look for endpoints that match our input parameters
            for endpoint in api_info.get('named_endpoints', {}):
                endpoint_info = api_info['named_endpoints'][endpoint]
                parameters = endpoint_info.get('parameters', [])
                param_names = [p.get('label', '').lower() for p in parameters]
                
                # Score based on matching parameter names
                matches = 0
                required_params = set(kwargs.keys())
                
                for param_name in param_names:
                    if any(key.lower() in param_name or param_name in key.lower() for key in required_params):
                        matches += 1
                
                # Prefer functions with image + mask for inpainting
                if 'image' in kwargs and 'mask' in kwargs:
                    if 'image' in param_names and 'mask' in param_names:
                        matches += 10  # High priority for inpainting
                
                # Return first endpoint with good matches
                if matches >= len(required_params) * 0.5:  # At least 50% match
                    fn_index = endpoint_info.get('fn_index', 0)
                    logger.info(f"Selected function {fn_index} for space with {matches} parameter matches")
                    return fn_index
            
            # Fallback to first endpoint
            logger.warning("No good parameter match found, using first endpoint")
            return 0
            
        except Exception as e:
            logger.error(f"Error analyzing API: {e}")
            return 0
    
    def _prepare_file_args(self, client: Client, fn_index: int, **kwargs) -> list:
        """Prepare arguments for the function call, converting bytes to temp files if needed"""
        try:
            api_info = client.view_api()
            
            # Get parameter info for the function
            parameters = []
            for endpoint in api_info.get('named_endpoints', {}):
                endpoint_info = api_info['named_endpoints'][endpoint]
                if endpoint_info.get('fn_index') == fn_index:
                    parameters = endpoint_info.get('parameters', [])
                    break
            
            args = []
            temp_files = []
            
            for i, param in enumerate(parameters):
                param_label = param.get('label', '').lower()
                param_type = param.get('python_type', {}).get('type', '')
                
                # Match parameter to our kwargs
                matched_value = None
                for key, value in kwargs.items():
                    if (key.lower() in param_label or 
                        param_label in key.lower() or
                        (key == 'image' and 'image' in param_label) or
                        (key == 'mask' and 'mask' in param_label) or
                        (key == 'prompt' and 'prompt' in param_label)):
                        matched_value = value
                        break
                
                if matched_value is None:
                    # Use default or None
                    args.append(param.get('default'))
                elif isinstance(matched_value, bytes):
                    # Create temporary file for image data
                    temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
                    temp_file.write(matched_value)
                    temp_file.close()
                    temp_files.append(temp_file.name)
                    args.append(temp_file.name)
                else:
                    # Use value directly (strings, numbers, etc.)
                    args.append(matched_value)
            
            logger.debug(f"Prepared {len(args)} arguments for function {fn_index}")
            return args, temp_files
            
        except Exception as e:
            logger.error(f"Error preparing arguments: {e}")
            # Fallback: try to use values in order provided
            args = []
            temp_files = []
            for value in kwargs.values():
                if isinstance(value, bytes):
                    temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
                    temp_file.write(value)
                    temp_file.close()
                    temp_files.append(temp_file.name)
                    args.append(temp_file.name)
                else:
                    args.append(value)
            return args, temp_files
    
    def _normalize_response(self, result: Any) -> bytes:
        """Convert response to PNG bytes"""
        if isinstance(result, bytes):
            return result
        elif isinstance(result, str):
            if result.startswith('http'):
                # Download from URL
                response = requests.get(result, timeout=30)
                response.raise_for_status()
                return response.content
            else:
                # Assume it's a file path
                with open(result, 'rb') as f:
                    return f.read()
        elif hasattr(result, 'read'):
            # File-like object
            return result.read()
        elif isinstance(result, (list, tuple)) and len(result) > 0:
            # Try first element of list/tuple
            return self._normalize_response(result[0])
        else:
            raise ValueError(f"Cannot convert result to bytes: {type(result)}")
    
    def call(self, space_id: str, fn_index: Optional[int] = None, **kwargs) -> bytes:
        """Call a HuggingFace Space with retry logic"""
        for attempt in range(self.max_retries):
            try:
                client = self._get_client(space_id)
                
                # Find function if not specified
                if fn_index is None:
                    fn_index = self._find_matching_function(client, **kwargs)
                
                # Prepare arguments
                args, temp_files = self._prepare_file_args(client, fn_index, **kwargs)
                
                start_time = time.time()
                logger.info(f"Calling space {space_id}, function {fn_index} with {len(args)} args")
                
                try:
                    # Call the space
                    result = client.predict(*args, fn_index=fn_index)
                    duration = time.time() - start_time
                    
                    logger.info(f"Space call completed in {duration:.2f}s")
                    
                    # Normalize response to bytes
                    output_bytes = self._normalize_response(result)
                    
                    return output_bytes
                    
                finally:
                    # Clean up temp files
                    for temp_file in temp_files:
                        try:
                            os.unlink(temp_file)
                        except:
                            pass
                
            except Exception as e:
                logger.error(f"Attempt {attempt + 1} failed for space {space_id}: {e}")
                
                if attempt < self.max_retries - 1:
                    wait_time = min(self.retry_delay * (2 ** attempt), self.max_wait)
                    logger.info(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    # Final attempt failed
                    raise Exception(f"Space {space_id} failed after {self.max_retries} attempts: {str(e)}")

# Global instance
space_caller = SpaceCaller()
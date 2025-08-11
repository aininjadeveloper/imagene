"""
HuggingFace Spaces client wrapper for fallback AI processing
Uses gradio_client with robust error handling and retries
"""
import os
import time
import tempfile
import logging
from typing import Dict, Any, Optional
from gradio_client import Client, file
from .deepinfra import ProviderError

logger = logging.getLogger(__name__)

class SpacesClient:
    """HuggingFace Spaces client with caching and retry logic"""
    
    def __init__(self):
        self._clients = {}  # Cache for Client instances
        self.hf_token = os.environ.get('HF_AUTH')
        
    def _get_client(self, space_id: str) -> Client:
        """Get or create a cached client for the given space"""
        if space_id not in self._clients:
            try:
                if self.hf_token:
                    client = Client(space_id, hf_token=self.hf_token)
                else:
                    client = Client(space_id)
                self._clients[space_id] = client
                logger.info(f"Created Spaces client for: {space_id}")
            except Exception as e:
                raise ProviderError(503, f"Failed to connect to space {space_id}: {e}")
        
        return self._clients[space_id]
    
    def view_api(self, space_id: str) -> Optional[Dict]:
        """Get API info for a space to discover available functions"""
        try:
            client = self._get_client(space_id)
            return client.view_api()
        except Exception as e:
            logger.error(f"Failed to get API info for {space_id}: {e}")
            return None
    
    def _find_matching_function(self, api_info: Optional[Dict], required_inputs: list) -> str:
        """Find a function that accepts the required inputs"""
        if not api_info:
            return "/predict"  # Default fallback
        
        try:
            # Handle different API info formats
            endpoints = None
            if hasattr(api_info, 'named_endpoints'):
                endpoints = api_info.named_endpoints
            elif isinstance(api_info, dict) and 'named_endpoints' in api_info:
                endpoints = api_info['named_endpoints']
            
            if endpoints:
                for endpoint_name, endpoint_info in endpoints.items():
                    if 'parameters' in endpoint_info:
                        param_names = [p.get('parameter_name', '').lower() for p in endpoint_info['parameters']]
                        # Check if all required inputs are covered
                        if all(inp.lower() in ' '.join(param_names) for inp in required_inputs):
                            return endpoint_name
                
                # If no exact match, try the first endpoint
                endpoint_list = list(endpoints.keys())
                if endpoint_list:
                    return endpoint_list[0]
        except Exception as e:
            logger.warning(f"Error parsing API info: {e}")
        
        return "/predict"  # Default fallback
    
    def _prepare_files(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """Convert bytes to temporary files for gradio_client"""
        prepared = {}
        temp_files = []
        
        for key, value in kwargs.items():
            if isinstance(value, bytes):
                # Create temporary file
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                    tmp.write(value)
                    tmp_path = tmp.name
                prepared[key] = file(tmp_path)
                temp_files.append(tmp_path)
            else:
                prepared[key] = value
        
        return prepared, temp_files
    
    def _extract_result(self, result: Any) -> bytes:
        """Extract bytes from various Space result formats"""
        if isinstance(result, bytes):
            return result
        elif isinstance(result, str) and os.path.exists(result):
            with open(result, 'rb') as f:
                return f.read()
        elif isinstance(result, (list, tuple)) and len(result) > 0:
            # Try each element in the result
            for item in result:
                if isinstance(item, str) and os.path.exists(item):
                    with open(item, 'rb') as f:
                        return f.read()
        elif hasattr(result, 'save'):
            # PIL Image
            with tempfile.NamedTemporaryFile(suffix='.png') as tmp:
                result.save(tmp.name, 'PNG')
                with open(tmp.name, 'rb') as f:
                    return f.read()
        
        raise ProviderError(422, f"Could not extract bytes from Space result: {type(result)}")
    
    def call(self, space_id: str, kwargs: Dict[str, Any], timeout: int = 120) -> bytes:
        """Call a Space with retry logic for sleeping/busy states"""
        client = self._get_client(space_id)
        
        # Prepare inputs
        prepared_kwargs, temp_files = self._prepare_files(kwargs)
        
        # Retry logic for sleeping/busy spaces
        max_retries = 6  # ~60 seconds total with exponential backoff
        
        try:
            for attempt in range(max_retries):
                try:
                    logger.info(f"Calling {space_id} (attempt {attempt + 1})")
                    
                    # Try different calling strategies
                    result = None
                    
                    # Strategy 1: Named parameters with API discovery
                    try:
                        api_info = self.view_api(space_id)
                        func_name = self._find_matching_function(api_info, list(kwargs.keys()))
                        result = client.predict(**prepared_kwargs, api_name=func_name)
                    except Exception as e1:
                        logger.warning(f"Named parameter call failed: {e1}")
                        
                        # Strategy 2: Positional arguments
                        try:
                            if 'image' in prepared_kwargs and 'mask' in prepared_kwargs and 'prompt' in prepared_kwargs:
                                # Inpainting: image, mask, prompt
                                result = client.predict(
                                    prepared_kwargs['image'], 
                                    prepared_kwargs['mask'], 
                                    prepared_kwargs['prompt']
                                )
                            elif 'image' in prepared_kwargs and 'prompt' in prepared_kwargs:
                                # img2img: image, prompt, strength (optional)
                                args = [prepared_kwargs['image'], prepared_kwargs['prompt']]
                                if 'strength' in prepared_kwargs:
                                    args.append(prepared_kwargs['strength'])
                                result = client.predict(*args)
                            elif 'image' in prepared_kwargs and space_id == "finegrain/finegrain-image-enhancer":
                                # Finegrain enhancer needs specific parameters
                                result = client.predict(
                                    prepared_kwargs['image'],  # input_image
                                    "Enhance this image",      # prompt (required)
                                    "",                        # negative_prompt
                                    42,                        # seed
                                    2,                         # upscale_factor
                                    api_name="/predict"
                                )
                            elif 'image' in prepared_kwargs:
                                # Background removal: just image
                                result = client.predict(prepared_kwargs['image'])
                        except Exception as e2:
                            logger.error(f"Positional call failed: {e2}")
                            raise e2
                    
                    if result is not None:
                        return self._extract_result(result)
                    else:
                        raise ProviderError(422, f"Space {space_id} returned no result")
                
                except Exception as e:
                    error_msg = str(e).lower()
                    
                    if any(keyword in error_msg for keyword in ['sleeping', 'loading', 'starting', 'busy', 'queue']):
                        if attempt < max_retries - 1:
                            wait_time = 2 ** attempt  # Exponential backoff
                            logger.warning(f"Space {space_id} is {error_msg}, retrying in {wait_time}s...")
                            time.sleep(wait_time)
                            continue
                        else:
                            raise ProviderError(503, f"Space {space_id} unavailable after {max_retries} attempts")
                    else:
                        # Non-retryable error
                        raise ProviderError(500, f"Space {space_id} error: {str(e)}")
            
            raise ProviderError(503, f"Max retries exceeded for space {space_id}")
            
        finally:
            # Clean up temp files
            for temp_file in temp_files:
                try:
                    os.unlink(temp_file)
                except OSError:
                    pass
    
    def img2img(self, image_bytes: bytes, prompt: str, strength: float, space_id: str) -> bytes:
        """Image-to-image transformation via Space"""
        kwargs = {
            'image': image_bytes,
            'prompt': prompt,
            'strength': strength
        }
        return self.call(space_id, kwargs)
    
    def inpaint(self, image_bytes: bytes, mask_bytes: bytes, prompt: str, space_id: str) -> bytes:
        """Image inpainting via Space"""
        kwargs = {
            'image': image_bytes,
            'mask': mask_bytes,
            'prompt': prompt
        }
        return self.call(space_id, kwargs)
    
    def upscale(self, image_bytes: bytes, scale: int, space_id: str) -> bytes:
        """Image upscaling via Space"""
        kwargs = {
            'image': image_bytes,
            'scale': scale
        }
        return self.call(space_id, kwargs)
    
    def enhance(self, image_bytes: bytes, scale_or_none: Optional[int], space_id: str) -> bytes:
        """Image enhancement/upscaling via Space"""
        kwargs = {'image': image_bytes}
        if scale_or_none:
            kwargs['scale'] = scale_or_none
        return self.call(space_id, kwargs)
    
    def remove_bg(self, image_bytes: bytes, space_id: str) -> bytes:
        """Background removal via Space"""
        # Use a simpler, more reliable background removal space
        if "Kolors" in space_id:
            # Use RMBG-1.4 space which is more reliable
            space_id = "briaai/RMBG-1.4"
        elif "not-lain" in space_id:
            # Use alternative reliable space
            space_id = "briaai/RMBG-1.4"
            
        kwargs = {'image': image_bytes}
        return self.call(space_id, kwargs)

# Global instance
spaces_client = SpacesClient()
"""
SpaceCaller wrapper for gradio_client
Handles lazy initialization, API discovery, and file management
"""
import os
import tempfile
import logging
from typing import Dict, Any, Union, Optional
from gradio_client import Client
import requests
from io import BytesIO
from PIL import Image

logger = logging.getLogger(__name__)

class SpaceCaller:
    """Wrapper for gradio_client with caching and file handling"""
    
    def __init__(self, space_id: str):
        self.space_id = space_id
        self._client = None
        self._api_info = None
        
    def _get_client(self) -> Client:
        """Lazy-create and cache Client instance"""
        if self._client is None:
            logger.info(f"Initializing client for space: {self.space_id}")
            self._client = Client(self.space_id)
        return self._client
    
    def _get_api_info(self) -> Dict:
        """Cache view_api() result"""
        if self._api_info is None:
            client = self._get_client()
            api_result = client.view_api()
            # Ensure we return a dict
            if isinstance(api_result, dict):
                self._api_info = api_result
            else:
                self._api_info = {}
                logger.warning(f"Unexpected API info format: {type(api_result)}")
            logger.debug(f"API info for {self.space_id}: {self._api_info}")
        return self._api_info
    
    def _create_temp_file(self, file_bytes: bytes, extension: str = ".png") -> str:
        """Create temporary file from bytes"""
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as tmp:
            tmp.write(file_bytes)
            return tmp.name
    
    def _normalize_output_to_bytes(self, output: Any) -> bytes:
        """Convert various output formats to PNG bytes"""
        if isinstance(output, bytes):
            return output
        
        if isinstance(output, str):
            # Could be a file path or URL
            if output.startswith(('http://', 'https://')):
                # Download from URL
                response = requests.get(output)
                response.raise_for_status()
                return response.content
            elif os.path.exists(output):
                # Read from file path
                with open(output, 'rb') as f:
                    return f.read()
        
        if hasattr(output, 'read') and callable(getattr(output, 'read')):
            # File-like object
            return output.read()
        
        # Try to handle PIL Image objects
        if hasattr(output, 'save') and callable(getattr(output, 'save')):
            buffer = BytesIO()
            output.save(buffer, format='PNG')
            return buffer.getvalue()
        
        raise ValueError(f"Cannot convert output to bytes: {type(output)}")
    
    def predict(self, fn_name_or_index: Union[str, int], *args, **kwargs) -> bytes:
        """
        Call Space endpoint and return normalized bytes
        
        Args:
            fn_name_or_index: Function name or index to call
            *args: Positional arguments to pass to the function
            **kwargs: Keyword arguments to pass to the function
            
        Returns:
            bytes: Normalized PNG bytes
        """
        client = self._get_client()
        
        # Convert bytes arguments to temp files if needed
        processed_kwargs = {}
        temp_files = []
        
        try:
            for key, value in kwargs.items():
                if isinstance(value, bytes):
                    # Create temp file for bytes
                    temp_path = self._create_temp_file(value)
                    temp_files.append(temp_path)
                    processed_kwargs[key] = temp_path
                else:
                    processed_kwargs[key] = value
            
            # Process positional arguments
            processed_args = []
            for arg in args:
                if isinstance(arg, bytes):
                    temp_path = self._create_temp_file(arg)
                    temp_files.append(temp_path)
                    processed_args.append(temp_path)
                else:
                    processed_args.append(arg)
            
            logger.info(f"Calling {self.space_id} function {fn_name_or_index} with {len(processed_args)} args and {len(processed_kwargs)} kwargs")
            
            # Make the prediction with both positional and keyword arguments
            if processed_args and processed_kwargs:
                result = client.predict(fn_name_or_index, *processed_args, **processed_kwargs)
            elif processed_args:
                result = client.predict(fn_name_or_index, *processed_args)
            else:
                result = client.predict(fn_name_or_index, **processed_kwargs)
            
            # Handle different result formats
            if isinstance(result, (list, tuple)) and len(result) > 0:
                # Take first result if multiple outputs
                output = result[0]
            else:
                output = result
            
            # Convert to bytes
            output_bytes = self._normalize_output_to_bytes(output)
            
            # Validate it's a valid image
            try:
                with Image.open(BytesIO(output_bytes)) as img:
                    # Convert to PNG if needed
                    if img.format != 'PNG':
                        buffer = BytesIO()
                        img.save(buffer, format='PNG')
                        output_bytes = buffer.getvalue()
            except Exception as e:
                logger.warning(f"Output validation failed: {e}")
                # Return as-is if can't validate
            
            logger.info(f"Successfully processed {self.space_id}, output size: {len(output_bytes)} bytes")
            return output_bytes
            
        finally:
            # Clean up temp files
            for temp_file in temp_files:
                try:
                    os.unlink(temp_file)
                except:
                    pass
    
    def get_endpoint_info(self, fn_name_or_index: Union[str, int]) -> Dict:
        """Get information about a specific endpoint"""
        api_info = self._get_api_info()
        
        if isinstance(fn_name_or_index, str):
            # Find by name
            for endpoint in api_info.get('named_endpoints', []):
                if endpoint.get('name') == fn_name_or_index:
                    return endpoint
        else:
            # Find by index
            endpoints = api_info.get('unnamed_endpoints', [])
            if 0 <= fn_name_or_index < len(endpoints):
                return endpoints[fn_name_or_index]
        
        raise ValueError(f"Endpoint {fn_name_or_index} not found in {self.space_id}")
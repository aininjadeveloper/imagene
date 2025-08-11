"""
Image I/O utilities for reading, converting, and saving images
"""
import uuid
import base64
import logging
from io import BytesIO
from PIL import Image
from fastapi import UploadFile

logger = logging.getLogger(__name__)

def to_png_bytes(upload: UploadFile) -> bytes:
    """Convert uploaded file to PNG bytes"""
    # Read the uploaded file
    file_content = upload.file.read()
    
    # Open with PIL and convert to PNG
    image = Image.open(BytesIO(file_content))
    
    # Convert to RGB if necessary (for JPEG compatibility)
    if image.mode in ('RGBA', 'LA', 'P'):
        # Keep alpha channel for transparent images
        if image.mode == 'P':
            image = image.convert('RGBA')
    elif image.mode not in ('RGB', 'RGBA'):
        image = image.convert('RGB')
    
    # Save as PNG
    png_buffer = BytesIO()
    image.save(png_buffer, format='PNG')
    return png_buffer.getvalue()

def b64_data_url(png_bytes: bytes) -> str:
    """Convert PNG bytes to base64 data URL"""
    b64_string = base64.b64encode(png_bytes).decode('utf-8')
    return f"data:image/png;base64,{b64_string}"

def save_static(png_bytes: bytes) -> str:
    """Save PNG bytes to static directory and return URL path"""
    # Generate unique filename
    filename = f"{uuid.uuid4().hex}.png"
    filepath = f"static/{filename}"
    
    # Ensure static directory exists
    import os
    os.makedirs('static', exist_ok=True)
    
    # Write file
    with open(filepath, 'wb') as f:
        f.write(png_bytes)
    
    return f"/static/{filename}"

def png_to_base64(png_bytes: bytes) -> str:
    """Convert PNG bytes to base64 string (without data URL prefix)"""
    return base64.b64encode(png_bytes).decode('utf-8')
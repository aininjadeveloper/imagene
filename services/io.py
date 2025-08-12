"""
Image I/O utilities for reading, converting, and saving images
"""
import uuid
import base64
import logging
from io import BytesIO
from PIL import Image
# Compatible with both FastAPI UploadFile and Flask FileStorage

logger = logging.getLogger(__name__)

def to_png_bytes(upload) -> bytes:
    """Convert uploaded file to PNG bytes - compatible with Flask and FastAPI"""
    # Handle different upload types
    if hasattr(upload, 'file'):
        # FastAPI UploadFile
        file_content = upload.file.read()
    elif hasattr(upload, 'read'):
        # Flask FileStorage or BytesIO
        file_content = upload.read()
    else:
        # Direct bytes
        file_content = upload
    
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

def convert_format_bytes(image_bytes: bytes, target_format: str) -> bytes:
    """Convert image bytes to target format"""
    # Open with PIL
    image = Image.open(BytesIO(image_bytes))
    
    # Handle format-specific conversions
    if target_format.upper() == 'JPG' or target_format.upper() == 'JPEG':
        # Convert to RGB for JPEG (no alpha channel)
        if image.mode in ('RGBA', 'LA', 'P'):
            # Create white background for transparent images
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
            image = background
        elif image.mode != 'RGB':
            image = image.convert('RGB')
        target_format = 'JPEG'  # PIL uses 'JPEG' not 'JPG'
    elif target_format.upper() == 'PNG':
        # Keep alpha channel for PNG
        if image.mode == 'P':
            image = image.convert('RGBA')
        elif image.mode not in ('RGB', 'RGBA'):
            image = image.convert('RGBA')
    elif target_format.upper() == 'WEBP':
        # WEBP supports both RGB and RGBA
        if image.mode == 'P':
            image = image.convert('RGBA')
    
    # Save to buffer
    output_buffer = BytesIO()
    image.save(output_buffer, format=target_format.upper())
    return output_buffer.getvalue()

def get_image_dimensions(image_bytes: bytes) -> tuple:
    """Get image dimensions from bytes"""
    image = Image.open(BytesIO(image_bytes))
    return image.size  # (width, height)

def validate_image_format(image_bytes: bytes) -> bool:
    """Validate if bytes represent a valid image"""
    try:
        image = Image.open(BytesIO(image_bytes))
        image.verify()
        return True
    except Exception:
        return False
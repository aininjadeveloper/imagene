"""
File I/O utilities for ImageGene
Handles image format conversion and base64 encoding
"""
import base64
import hashlib
from io import BytesIO
from PIL import Image
import logging

logger = logging.getLogger(__name__)

def to_png_bytes(file_upload) -> bytes:
    """Convert uploaded file to PNG bytes"""
    try:
        # Read the file content
        file_upload.seek(0)
        file_content = file_upload.read()
        file_upload.seek(0)  # Reset for potential reuse
        
        # Open with PIL and convert to PNG
        with Image.open(BytesIO(file_content)) as img:
            # Convert to RGB if necessary (for JPEG inputs)
            if img.mode in ('RGBA', 'LA'):
                # Keep transparency
                if img.mode == 'LA':
                    img = img.convert('RGBA')
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Save as PNG
            png_buffer = BytesIO()
            img.save(png_buffer, format='PNG')
            return png_buffer.getvalue()
            
    except Exception as e:
        logger.error(f"Error converting file to PNG: {e}")
        raise ValueError(f"Invalid image file: {e}")

def to_b64(img_bytes: bytes) -> str:
    """Convert image bytes to data URL base64 string"""
    b64_string = base64.b64encode(img_bytes).decode('utf-8')
    return f"data:image/png;base64,{b64_string}"

def get_image_hash(img_bytes: bytes) -> str:
    """Get SHA256 hash of image bytes"""
    return hashlib.sha256(img_bytes).hexdigest()

def get_image_dimensions(img_bytes: bytes) -> tuple:
    """Get image dimensions (width, height)"""
    with Image.open(BytesIO(img_bytes)) as img:
        return img.size

def validate_image_file(file_upload, max_size_mb: int = 12) -> bool:
    """Validate uploaded image file"""
    # Check file size
    file_upload.seek(0, 2)  # Seek to end
    file_size = file_upload.tell()
    file_upload.seek(0)  # Reset
    
    if file_size > max_size_mb * 1024 * 1024:
        raise ValueError(f"File too large. Maximum size is {max_size_mb}MB")
    
    # Try to open as image
    try:
        file_content = file_upload.read()
        file_upload.seek(0)
        with Image.open(BytesIO(file_content)) as img:
            # Basic validation
            if img.size[0] < 1 or img.size[1] < 1:
                raise ValueError("Invalid image dimensions")
            return True
    except Exception as e:
        raise ValueError(f"Invalid image file: {e}")

def convert_format_bytes(img_bytes: bytes, target_format: str) -> bytes:
    """Convert image bytes to specified format"""
    try:
        with Image.open(BytesIO(img_bytes)) as img:
            output_buffer = BytesIO()
            
            # Handle different formats
            if target_format.upper() == 'JPG' or target_format.upper() == 'JPEG':
                # Convert RGBA to RGB for JPEG
                if img.mode in ('RGBA', 'LA'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'LA':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background
                img.save(output_buffer, format='JPEG', quality=95)
            elif target_format.upper() == 'PNG':
                img.save(output_buffer, format='PNG')
            elif target_format.upper() == 'WEBP':
                img.save(output_buffer, format='WEBP', quality=95)
            else:
                raise ValueError(f"Unsupported format: {target_format}")
            
            return output_buffer.getvalue()
            
    except Exception as e:
        logger.error(f"Error converting image format: {e}")
        raise ValueError(f"Format conversion failed: {e}")
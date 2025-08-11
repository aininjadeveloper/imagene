"""
File storage utilities for ImageGene
Handles temporary uploads and static file serving
"""
import os
import uuid
import tempfile
from typing import Optional
from PIL import Image
from io import BytesIO
import logging

logger = logging.getLogger(__name__)

# Ensure static directories exist
STATIC_DIR = "static"
IMAGES_DIR = os.path.join(STATIC_DIR, "images")
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(IMAGES_DIR, exist_ok=True)

def save_upload_temp(file_bytes: bytes, extension: str = ".png") -> str:
    """Save uploaded file to temp directory"""
    temp_path = os.path.join(tempfile.gettempdir(), f"{uuid.uuid4()}{extension}")
    with open(temp_path, 'wb') as f:
        f.write(file_bytes)
    return temp_path

def save_output_static(image_bytes: bytes, extension: str = ".png") -> str:
    """
    Save output image to static directory and return absolute URL
    
    Args:
        image_bytes: Image data as bytes
        extension: File extension (default .png)
        
    Returns:
        str: Absolute URL to the saved file
    """
    # Generate unique filename
    filename = f"{uuid.uuid4()}{extension}"
    filepath = os.path.join(IMAGES_DIR, filename)
    
    # Ensure image is in correct format
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            # Convert to RGB for JPEG, keep RGBA for PNG
            if extension.lower() in ['.jpg', '.jpeg']:
                if img.mode in ('RGBA', 'LA'):
                    # Create white background for transparent images
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'RGBA':
                        background.paste(img, mask=img.split()[3])
                    else:
                        background.paste(img, mask=img.split()[1])
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
                    
            elif extension.lower() == '.png':
                # PNG can handle any mode, but ensure it's RGBA for transparency
                if img.mode not in ('RGBA', 'RGB', 'L', 'LA'):
                    img = img.convert('RGBA')
                    
            elif extension.lower() == '.webp':
                # WebP supports transparency
                if img.mode not in ('RGBA', 'RGB'):
                    img = img.convert('RGBA')
            
            # Save to file
            img.save(filepath, optimize=True, quality=95)
            
    except Exception as e:
        logger.error(f"Error processing image: {e}")
        # Fallback: save raw bytes
        with open(filepath, 'wb') as f:
            f.write(image_bytes)
    
    # Get base URL from environment or construct default
    base_url = os.environ.get('PUBLIC_BASE_URL', 'http://localhost:5000')
    if base_url.endswith('/'):
        base_url = base_url[:-1]
    
    absolute_url = f"{base_url}/static/images/{filename}"
    logger.info(f"Saved output to {filepath}, URL: {absolute_url}")
    
    return absolute_url

def convert_to_png(image_bytes: bytes) -> bytes:
    """Convert any image format to PNG bytes"""
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            buffer = BytesIO()
            
            # Preserve transparency if present
            if img.mode in ('RGBA', 'LA'):
                img.save(buffer, format='PNG')
            else:
                # Convert to RGB first to avoid palette issues
                if img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                img.save(buffer, format='PNG')
            
            return buffer.getvalue()
            
    except Exception as e:
        logger.error(f"Error converting to PNG: {e}")
        raise ValueError(f"Cannot convert image to PNG: {e}")

def get_image_info(image_bytes: bytes) -> dict:
    """Get image metadata"""
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            return {
                'width': img.width,
                'height': img.height,
                'mode': img.mode,
                'format': img.format,
                'size_bytes': len(image_bytes)
            }
    except Exception as e:
        logger.error(f"Error getting image info: {e}")
        return {
            'width': 0,
            'height': 0,
            'mode': 'unknown',
            'format': 'unknown',
            'size_bytes': len(image_bytes)
        }

def cleanup_temp_file(filepath: str) -> None:
    """Clean up temporary file"""
    try:
        if os.path.exists(filepath):
            os.unlink(filepath)
    except Exception as e:
        logger.warning(f"Failed to cleanup temp file {filepath}: {e}")
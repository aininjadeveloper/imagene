"""
Storage utilities for saving uploads and outputs
"""
import os
import uuid
import tempfile
from pathlib import Path

def save_upload_temp(file_bytes: bytes, suffix: str = '.png') -> str:
    """Save upload to temporary file"""
    temp_file = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    temp_file.write(file_bytes)
    temp_file.close()
    return temp_file.name

def save_output_static(file_bytes: bytes, prefix: str = 'output') -> tuple:
    """Save output to static directory and return filename and URL"""
    # Ensure static directory exists
    static_dir = Path('static/images')
    static_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename
    filename = f"{prefix}_{uuid.uuid4().hex}.png"
    filepath = static_dir / filename
    
    # Save file
    with open(filepath, 'wb') as f:
        f.write(file_bytes)
    
    # Build public URL
    public_base = os.environ.get('PUBLIC_BASE_URL', '')
    if public_base:
        url = f"{public_base.rstrip('/')}/static/images/{filename}"
    else:
        url = f"/static/images/{filename}"
    
    return filename, url

def cleanup_temp_file(filepath: str):
    """Clean up temporary file"""
    try:
        os.unlink(filepath)
    except:
        pass
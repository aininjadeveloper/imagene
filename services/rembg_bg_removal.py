# services/rembg_bg_removal.py
"""
Rembg background removal service - professional implementation using the rembg library
Replaces the previous U2Net implementation with improved quality and reliability
"""

import logging
import io
from typing import Dict, Any, Optional, Tuple
from PIL import Image

def remove_background_rembg(image_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
    """
    Remove background using rembg library with u2net model
    
    Args:
        image_bytes: Input image as bytes
        
    Returns:
        Tuple of (result_bytes, metadata_dict)
    """
    try:
        from .rembg import remove, new_session
        
        # Create rembg session with u2net model (best general purpose model)
        session = new_session("u2net")
        
        # Remove background - rembg handles everything internally
        result_bytes = remove(
            data=image_bytes,
            session=session,
            force_return_bytes=True
        )
        
        # Get original and result dimensions for metadata
        original_img = Image.open(io.BytesIO(image_bytes))
        result_img = Image.open(io.BytesIO(result_bytes))
        
        metadata = {
            'provider_used': 'rembg_local',
            'model_or_space': 'u2net',
            'method': 'local_rembg_processing',
            'original_size': original_img.size,
            'result_size': result_img.size,
            'has_transparency': result_img.mode in ('RGBA', 'LA'),
            'success': True
        }
        
        logging.info(f"Rembg background removal successful - {original_img.size} -> {result_img.size}")
        return result_bytes, metadata
        
    except ImportError as e:
        logging.error(f"Rembg library not available: {e}")
        raise Exception("Rembg background removal not available - library import failed")
    except Exception as e:
        logging.error(f"Rembg background removal failed: {e}")
        raise Exception(f"Background removal failed: {str(e)}")

def is_rembg_available() -> bool:
    """Check if rembg library is properly installed and available"""
    try:
        from .rembg import remove, new_session
        return True
    except ImportError:
        return False

# Main background removal function with fallback system
def remove_background_with_fallback(image_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
    """
    Remove background with fallback system:
    1. Try rembg (local processing - highest quality)
    2. Fallback to external APIs if needed
    
    Args:
        image_bytes: Input image as bytes
        
    Returns:
        Tuple of (result_bytes, metadata_dict)
    """
    # Try rembg first (local processing)
    if is_rembg_available():
        try:
            return remove_background_rembg(image_bytes)
        except Exception as e:
            logging.warning(f"Rembg failed, trying fallback: {e}")
    
    # Fallback to external API (existing system)
    try:
        # Import from main router
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(__file__)))
        from services.router import do_remove_bg
        
        result_bytes, provider_info = do_remove_bg(image_bytes)
        
        metadata = {
            'provider_used': 'external_api_fallback',
            'model_or_space': provider_info.get('model_or_space', 'unknown'),
            'method': 'external_api',
            'success': True
        }
        
        logging.info("Background removal completed using external API fallback")
        return result_bytes, metadata
        
    except Exception as e:
        logging.error(f"All background removal methods failed: {e}")
        raise Exception(f"Background removal failed: {str(e)}")
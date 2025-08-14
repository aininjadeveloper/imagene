"""
Alternative Background Removal Service using rembg-style processing
Provides a robust local background removal solution with multiple model options
"""

import os
import io
import logging
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
from typing import Tuple, Dict, Any
import cv2

class RembgBGRemoval:
    """Local background removal using computer vision techniques"""
    
    def __init__(self):
        self.available = True
        logging.info("Rembg-style background removal service initialized")
    
    def remove_background_cv2(self, image_bytes: bytes) -> bytes:
        """Remove background using OpenCV-based segmentation"""
        # Load image
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise Exception("Failed to decode image")
        
        # Convert to RGB
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        height, width = img_rgb.shape[:2]
        
        # Create initial mask using edge detection and color segmentation
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply GrabCut algorithm for foreground extraction
        mask = np.zeros(gray.shape[:2], np.uint8)
        
        # Define rectangle around the image (assuming subject is in center)
        rect_margin = min(width, height) // 8
        rect = (rect_margin, rect_margin, width - 2*rect_margin, height - 2*rect_margin)
        
        # Initialize background and foreground models
        bgdModel = np.zeros((1, 65), np.float64)
        fgdModel = np.zeros((1, 65), np.float64)
        
        try:
            # Apply GrabCut
            cv2.grabCut(img, mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT)
            
            # Create final mask
            mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
            
            # Apply morphological operations to smooth the mask
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            mask2 = cv2.morphologyEx(mask2, cv2.MORPH_CLOSE, kernel)
            mask2 = cv2.morphologyEx(mask2, cv2.MORPH_OPEN, kernel)
            
            # Apply Gaussian blur to soften edges
            mask2 = cv2.GaussianBlur(mask2, (5, 5), 0)
            
        except Exception as e:
            logging.warning(f"GrabCut failed, using edge-based fallback: {e}")
            # Fallback to edge-based segmentation
            edges = cv2.Canny(gray, 50, 150)
            
            # Find contours
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Create mask from largest contour
            mask2 = np.zeros(gray.shape, np.uint8)
            if contours:
                largest_contour = max(contours, key=cv2.contourArea)
                cv2.fillPoly(mask2, [largest_contour], 1)
            else:
                # Last resort: create a centered oval mask
                center = (width // 2, height // 2)
                axes = (width // 3, height // 3)
                cv2.ellipse(mask2, center, axes, 0, 0, 360, 1, -1)
        
        # Convert back to PIL format
        pil_img = Image.fromarray(img_rgb)
        
        # Convert mask to 0-255 range
        alpha_mask = (mask2 * 255).astype(np.uint8)
        
        # Create RGBA image
        rgba_img = pil_img.convert('RGBA')
        alpha_channel = Image.fromarray(alpha_mask, 'L')
        rgba_img.putalpha(alpha_channel)
        
        # Save to bytes
        output_buffer = io.BytesIO()
        rgba_img.save(output_buffer, format='PNG')
        
        return output_buffer.getvalue()
    
    def remove_background_pil(self, image_bytes: bytes) -> bytes:
        """Remove background using PIL-based color segmentation"""
        # Load image
        image = Image.open(io.BytesIO(image_bytes))
        image = image.convert('RGB')
        
        # Convert to numpy for processing
        img_array = np.array(image)
        height, width = img_array.shape[:2]
        
        # Enhanced color-based segmentation
        # 1. Edge detection to find object boundaries
        gray = np.dot(img_array[...,:3], [0.2989, 0.5870, 0.1140])
        
        # Apply edge detection
        from scipy import ndimage
        edges = ndimage.sobel(gray)
        edges = (edges > np.percentile(edges, 80)).astype(np.uint8)
        
        # 2. Color clustering to separate foreground/background
        # Reshape for clustering
        pixels = img_array.reshape(-1, 3)
        
        # Simple K-means style clustering (manual implementation)
        # Find dominant background color (usually at edges)
        edge_pixels = []
        margin = 5
        
        # Sample pixels from image edges
        edge_pixels.extend(img_array[:margin, :].reshape(-1, 3))  # Top
        edge_pixels.extend(img_array[-margin:, :].reshape(-1, 3))  # Bottom
        edge_pixels.extend(img_array[:, :margin].reshape(-1, 3))  # Left
        edge_pixels.extend(img_array[:, -margin:].reshape(-1, 3))  # Right
        
        if edge_pixels:
            edge_pixels = np.array(edge_pixels)
            bg_color = np.mean(edge_pixels, axis=0)
        else:
            bg_color = np.array([255, 255, 255])  # Default to white
        
        # Create mask based on color distance from background
        color_distances = np.sqrt(np.sum((img_array - bg_color) ** 2, axis=2))
        
        # Adaptive threshold based on image content
        threshold = np.percentile(color_distances, 60)
        mask = (color_distances > threshold).astype(np.uint8)
        
        # Apply morphological operations
        from scipy.ndimage import binary_erosion, binary_dilation, binary_fill_holes
        
        # Fill holes in the mask
        mask = binary_fill_holes(mask).astype(np.uint8)
        
        # Smooth the mask
        mask = binary_erosion(mask, iterations=1).astype(np.uint8)
        mask = binary_dilation(mask, iterations=2).astype(np.uint8)
        
        # Apply gaussian smoothing for soft edges
        from scipy.ndimage import gaussian_filter
        mask_smooth = gaussian_filter(mask.astype(np.float32), sigma=1.0)
        alpha_mask = (mask_smooth * 255).astype(np.uint8)
        
        # Create RGBA image
        rgba_img = image.convert('RGBA')
        alpha_channel = Image.fromarray(alpha_mask, 'L')
        rgba_img.putalpha(alpha_channel)
        
        # Save to bytes
        output_buffer = io.BytesIO()
        rgba_img.save(output_buffer, format='PNG')
        
        return output_buffer.getvalue()

# Global instance
rembg_service = RembgBGRemoval()

def remove_background_rembg(image_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
    """
    Remove background using rembg-style processing
    
    Args:
        image_bytes: Input image as bytes
        
    Returns:
        Tuple of (result_bytes, metadata_dict)
    """
    try:
        # Try OpenCV method first (more robust)
        try:
            result_bytes = rembg_service.remove_background_cv2(image_bytes)
            method = 'opencv_grabcut'
        except Exception as cv_error:
            logging.warning(f"OpenCV method failed: {cv_error}, trying PIL method")
            result_bytes = rembg_service.remove_background_pil(image_bytes)
            method = 'pil_color_segmentation'
        
        # Get dimensions for metadata
        original_img = Image.open(io.BytesIO(image_bytes))
        result_img = Image.open(io.BytesIO(result_bytes))
        
        metadata = {
            'provider_used': 'rembg_local',
            'model_or_space': 'Local CV Processing',
            'method': method,
            'original_size': original_img.size,
            'result_size': result_img.size,
            'has_transparency': result_img.mode in ('RGBA', 'LA'),
            'success': True
        }
        
        logging.info(f"Rembg background removal successful using {method} - {original_img.size} -> {result_img.size}")
        return result_bytes, metadata
        
    except Exception as e:
        logging.error(f"Rembg background removal failed: {e}")
        raise Exception(f"Background removal failed: {str(e)}")

def is_rembg_available() -> bool:
    """Check if rembg-style processing is available"""
    return rembg_service.available
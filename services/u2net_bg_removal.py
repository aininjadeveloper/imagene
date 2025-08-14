# services/u2net_bg_removal.py
"""
U2Net background removal service - clean implementation using the provided U2Net model
Professional implementation with proper error handling and fallback system
"""

import os
import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image
import io
import logging
import sys
from typing import Dict, Any, Tuple
from skimage import transform
import torchvision.transforms as transforms
import requests

# Add U2Net model to path
current_dir = os.path.dirname(__file__)
u2net_model_path = os.path.join(current_dir, 'u2net_model')
sys.path.insert(0, u2net_model_path)

# Import U2Net model
try:
    from model.u2net import U2NET, U2NETP
    U2NET_AVAILABLE = True
    logging.info("U2Net model imported successfully")
except ImportError as e:
    logging.error(f"Failed to import U2Net model: {e}")
    U2NET_AVAILABLE = False
    U2NET = None
    U2NETP = None

class U2NetBGRemoval:
    """Clean U2Net-based background removal service"""
    
    def __init__(self, model_name='u2net'):
        self.model_name = model_name
        self.model = None
        self.device = torch.device('cpu')  # Use CPU to avoid numba compilation issues
        self.model_loaded = False
        self.transform = transforms.Compose([
            transforms.Resize((320, 320)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                               std=[0.229, 0.224, 0.225])
        ])
        
    def load_model(self):
        """Load the U2Net model"""
        if not U2NET_AVAILABLE:
            logging.error("U2Net model not available")
            return False
            
        if self.model_loaded:
            return True
            
        try:
            # Initialize model
            if self.model_name == 'u2net':
                self.model = U2NET(3, 1)
            else:
                self.model = U2NETP(3, 1)
                
            # Try to load pretrained weights if available
            weight_path = os.path.join(u2net_model_path, 'saved_models', self.model_name, f'{self.model_name}.pth')
            if os.path.exists(weight_path):
                try:
                    self.model.load_state_dict(torch.load(weight_path, map_location=self.device))
                    logging.info(f"Loaded pretrained weights from {weight_path}")
                except Exception as e:
                    logging.warning(f"Failed to load pretrained weights: {e}")
                    
            self.model.to(self.device)
            self.model.eval()
            self.model_loaded = True
            
            logging.info(f"U2Net model {self.model_name} loaded successfully on {self.device}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to load U2Net model: {e}")
            return False
    
    def preprocess_image(self, image):
        """Preprocess image for U2Net"""
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Apply transforms
        input_tensor = self.transform(image).unsqueeze(0)
        return input_tensor.to(self.device)
    
    def postprocess_mask(self, mask, original_size):
        """Postprocess the mask to original size with enhanced processing"""
        # Convert to numpy
        mask_np = mask.squeeze().cpu().detach().numpy()
        
        # Normalize to 0-1 range more carefully
        mask_min, mask_max = mask_np.min(), mask_np.max()
        if mask_max > mask_min:
            mask_np = (mask_np - mask_min) / (mask_max - mask_min)
        else:
            # If no variation, assume background
            mask_np = np.zeros_like(mask_np)
        
        # Apply sigmoid-like enhancement to improve contrast
        mask_np = 1 / (1 + np.exp(-8 * (mask_np - 0.5)))
        
        # Use Gaussian blur for smoother edges BEFORE thresholding
        from scipy.ndimage import gaussian_filter
        mask_smooth = gaussian_filter(mask_np, sigma=2.0)
        
        # Use a more sophisticated threshold
        # Find the optimal threshold using Otsu's method
        from skimage.filters import threshold_otsu
        try:
            thresh = threshold_otsu(mask_smooth)
            thresh = max(0.3, min(0.7, thresh))  # More conservative bounds
        except:
            thresh = 0.5  # Fallback
        
        # Apply threshold to create soft mask (not binary)
        mask_soft = np.clip((mask_smooth - thresh) / (1.0 - thresh), 0, 1)
        
        # Apply additional smoothing for ultra-smooth edges
        mask_final = gaussian_filter(mask_soft, sigma=1.5)
        
        # Apply feathering for even smoother edges
        from scipy.ndimage import binary_erosion, binary_dilation
        try:
            # Create a feathered edge effect
            eroded = binary_erosion(mask_final > 0.5, iterations=2)
            dilated = binary_dilation(mask_final > 0.5, iterations=2)
            edge_zone = dilated.astype(float) - eroded.astype(float)
            
            # Apply gradient to edge zone
            feathered_mask = eroded.astype(float) + edge_zone * mask_final
            mask_final = gaussian_filter(feathered_mask, sigma=1.0)
        except:
            pass  # Fall back to basic smoothing if morphology fails
        
        # Resize to original size with smooth interpolation
        mask_resized = transform.resize(mask_final, original_size, 
                                      anti_aliasing=True, preserve_range=True)
        
        # Convert to 0-255 range
        mask_resized = (mask_resized * 255).astype(np.uint8)
        
        return mask_resized
    
    def remove_background(self, image_bytes):
        """Remove background from image using U2Net"""
        if not self.load_model():
            raise Exception("U2Net model failed to load")
        
        try:
            # Load image
            image = Image.open(io.BytesIO(image_bytes))
            original_size = image.size[::-1]  # PIL size is (width, height), we need (height, width)
            
            # Preprocess
            input_tensor = self.preprocess_image(image)
            
            # Forward pass
            with torch.no_grad():
                d1, d2, d3, d4, d5, d6, d7 = self.model(input_tensor)
                
                # Use the first output (d1) which is the main prediction
                pred = d1[:, 0, :, :]
                pred = F.sigmoid(pred)
            
            # Postprocess mask
            mask = self.postprocess_mask(pred, original_size)
            
            # Apply mask to original image
            image_np = np.array(image)
            
            # Create RGBA image - handle different input formats
            if len(image_np.shape) == 3 and image_np.shape[2] == 3:
                # RGB image
                rgba_image = np.zeros((image_np.shape[0], image_np.shape[1], 4), dtype=np.uint8)
                rgba_image[:, :, :3] = image_np
                rgba_image[:, :, 3] = mask
            elif len(image_np.shape) == 3 and image_np.shape[2] == 4:
                # RGBA image - replace alpha channel with mask
                rgba_image = image_np.copy()
                rgba_image[:, :, 3] = mask
            else:
                # Grayscale or other format - convert to RGB first
                if len(image_np.shape) == 2:
                    rgb_image = np.stack([image_np] * 3, axis=-1)
                else:
                    rgb_image = image_np[:, :, :3]  # Take only RGB channels
                rgba_image = np.zeros((rgb_image.shape[0], rgb_image.shape[1], 4), dtype=np.uint8)
                rgba_image[:, :, :3] = rgb_image
                rgba_image[:, :, 3] = mask
            
            # Convert back to PIL and save as bytes
            result_image = Image.fromarray(rgba_image, 'RGBA')
            output_buffer = io.BytesIO()
            result_image.save(output_buffer, format='PNG')
            
            return output_buffer.getvalue()
            
        except Exception as e:
            logging.error(f"U2Net background removal failed: {e}")
            raise Exception(f"Background removal failed: {str(e)}")

# Global instance
u2net_service = U2NetBGRemoval()

def remove_background_u2net(image_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
    """
    Remove background using U2Net model
    
    Args:
        image_bytes: Input image as bytes
        
    Returns:
        Tuple of (result_bytes, metadata_dict)
    """
    try:
        result_bytes = u2net_service.remove_background(image_bytes)
        
        # Get dimensions for metadata
        original_img = Image.open(io.BytesIO(image_bytes))
        result_img = Image.open(io.BytesIO(result_bytes))
        
        metadata = {
            'provider_used': 'u2net_local',
            'model_or_space': 'U2Net',
            'method': 'local_u2net_processing',
            'original_size': original_img.size,
            'result_size': result_img.size,
            'has_transparency': result_img.mode in ('RGBA', 'LA'),
            'success': True
        }
        
        logging.info(f"U2Net background removal successful - {original_img.size} -> {result_img.size}")
        return result_bytes, metadata
        
    except Exception as e:
        logging.error(f"U2Net background removal failed: {e}")
        raise Exception(f"Background removal failed: {str(e)}")

def is_u2net_available() -> bool:
    """Check if U2Net model is available"""
    return U2NET_AVAILABLE and u2net_service.load_model()

# Main background removal function with fallback system
def remove_background_with_fallback(image_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
    """
    Remove background with fallback system:
    1. Try U2Net (local processing - highest quality)
    2. Fallback to external APIs if needed
    
    Args:
        image_bytes: Input image as bytes
        
    Returns:
        Tuple of (result_bytes, metadata_dict)
    """
    # Try U2Net first (local processing)
    if is_u2net_available():
        try:
            return remove_background_u2net(image_bytes)
        except Exception as e:
            logging.warning(f"U2Net failed, trying fallback: {e}")
    
    # Try rembg-style processing as primary fallback
    try:
        from services.rembg_bg_removal import remove_background_rembg, is_rembg_available
        if is_rembg_available():
            return remove_background_rembg(image_bytes)
    except Exception as e:
        logging.warning(f"Rembg fallback failed: {e}")
    
    # Try external APIs as last resort
    try:
        from providers.deepinfra import remove_background_deepinfra
        return remove_background_deepinfra(image_bytes)
    except Exception as e:
        logging.warning(f"DeepInfra fallback failed: {e}")
    
    try:
        from providers.huggingface import remove_background_huggingface
        return remove_background_huggingface(image_bytes)
    except Exception as e:
        logging.warning(f"HuggingFace fallback failed: {e}")
    
    # If all methods fail
    logging.error("All background removal methods failed")
    raise Exception("Background removal service temporarily unavailable. Please try again later.")
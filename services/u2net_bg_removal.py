import os
import torch
import torch.nn as nn
import numpy as np
from PIL import Image
import io
import logging
import sys
from skimage import transform

# Add U2Net model to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'u2net_model'))

try:
    # Try relative import first (when used as module)
    from .u2net_model.model.u2net import U2NET, U2NETP
except (ImportError, ValueError):
    try:
        # Fallback to absolute import (when used from main app)
        from services.u2net_model.model.u2net import U2NET, U2NETP
    except ImportError as e:
        try:
            # Last resort - direct import with path manipulation
            current_dir = os.path.dirname(__file__)
            u2net_path = os.path.join(current_dir, 'u2net_model', 'model')
            if u2net_path not in sys.path:
                sys.path.insert(0, u2net_path)
            from u2net import U2NET, U2NETP
        except ImportError as e:
            logging.error(f"Failed to import U2Net model: {e}")
            U2NET = None
            U2NETP = None

class U2NetBGRemoval:
    """U2Net-based background removal service"""
    
    def __init__(self, model_name='u2net'):
        self.model_name = model_name
        self.model = None
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model_loaded = False
        
        # Create model directory if it doesn't exist
        self.model_dir = os.path.join(os.path.dirname(__file__), 'u2net_model', 'saved_models', model_name)
        os.makedirs(self.model_dir, exist_ok=True)
        
    def load_model(self):
        """Load the U2Net model"""
        if self.model_loaded or U2NET is None:
            return self.model_loaded
            
        try:
            # Initialize model
            if self.model_name == 'u2net' and U2NET is not None:
                self.model = U2NET(3, 1)
                model_path = os.path.join(self.model_dir, 'u2net.pth')
            elif self.model_name == 'u2netp' and U2NETP is not None:
                self.model = U2NETP(3, 1)
                model_path = os.path.join(self.model_dir, 'u2netp.pth')
            else:
                raise Exception("U2Net models not available")
                
            # Check if model file exists
            if os.path.exists(model_path):
                # Load pre-trained model
                self.model.load_state_dict(torch.load(model_path, map_location=self.device))
                logging.info(f"Loaded U2Net model from {model_path}")
            else:
                logging.warning(f"Model file not found at {model_path}. Using untrained model.")
                logging.info(f"To get better results, download the pre-trained model:")
                logging.info(f"u2net.pth (173.6 MB): https://drive.google.com/file/d/1ao1ovG1Qtx4b7EoskHXmi2E9rp5CHLcZ/view")
                logging.info(f"u2netp.pth (4.7 MB): https://drive.google.com/file/d/1rbSTGKAE-MTxBYHd-51l2hMOQPT_7EPy/view")
                logging.info(f"Place the downloaded file in: {model_path}")
                # Continue with untrained model for now - it will still work but with lower quality
                
            self.model.to(self.device)
            self.model.eval()
            self.model_loaded = True
            
            logging.info(f"U2Net model ({self.model_name}) loaded successfully on {self.device}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to load U2Net model: {e}")
            return False
    
    def preprocess_image(self, image_bytes):
        """Preprocess image for U2Net"""
        try:
            # Load image from bytes
            image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            
            # Convert to numpy array
            image_np = np.array(image)
            
            # Normalize and resize to 320x320 (U2Net input size)
            image_resized = transform.resize(image_np, (320, 320), mode='constant')
            
            # Normalize to [0, 1]
            image_normalized = image_resized / 255.0
            
            # Convert to tensor and add batch dimension
            image_tensor = torch.from_numpy(image_normalized).float()
            image_tensor = image_tensor.permute(2, 0, 1)  # HWC to CHW
            image_tensor = image_tensor.unsqueeze(0)  # Add batch dimension
            
            return image_tensor.to(self.device), image.size
            
        except Exception as e:
            logging.error(f"Image preprocessing failed: {e}")
            raise
    
    def postprocess_mask(self, mask_tensor, original_size):
        """Postprocess the predicted mask"""
        try:
            # Remove batch dimension and convert to numpy
            mask = mask_tensor.squeeze().cpu().data.numpy()
            
            # Normalize to [0, 1]
            mask_normalized = (mask - mask.min()) / (mask.max() - mask.min())
            
            # Convert to PIL Image and resize to original size
            mask_image = Image.fromarray((mask_normalized * 255).astype(np.uint8))
            mask_resized = mask_image.resize(original_size, Image.Resampling.BILINEAR)
            
            return np.array(mask_resized)
            
        except Exception as e:
            logging.error(f"Mask postprocessing failed: {e}")
            raise
    
    def remove_background(self, image_bytes):
        """Remove background from image using U2Net"""
        try:
            # Load model if not already loaded
            if not self.load_model():
                raise Exception("Failed to load U2Net model")
            
            # Preprocess image
            input_tensor, original_size = self.preprocess_image(image_bytes)
            
            # Run inference
            with torch.no_grad():
                if self.model is None:
                    raise Exception("Model not loaded")
                outputs = self.model(input_tensor)
                pred = outputs[0]  # Use the first output (highest resolution)
            
            # Postprocess mask
            mask = self.postprocess_mask(pred, original_size)
            
            # Apply mask to original image
            original_image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            original_np = np.array(original_image)
            
            # Create RGBA image
            result = np.zeros((original_np.shape[0], original_np.shape[1], 4), dtype=np.uint8)
            result[:, :, :3] = original_np  # RGB channels
            result[:, :, 3] = mask  # Alpha channel (mask)
            
            # Convert to PIL Image
            result_image = Image.fromarray(result, 'RGBA')
            
            # Convert to bytes
            output_buffer = io.BytesIO()
            result_image.save(output_buffer, format='PNG')
            output_bytes = output_buffer.getvalue()
            
            return output_bytes
            
        except Exception as e:
            logging.error(f"U2Net background removal failed: {e}")
            raise

# Global U2Net instance
u2net_service = None

def get_u2net_service():
    """Get or create U2Net service instance"""
    global u2net_service
    if u2net_service is None:
        u2net_service = U2NetBGRemoval(model_name='u2netp')  # Use smaller model by default
    return u2net_service

def u2net_remove_background(image_bytes):
    """Remove background using U2Net model"""
    try:
        service = get_u2net_service()
        return service.remove_background(image_bytes)
    except Exception as e:
        logging.error(f"U2Net background removal failed: {e}")
        raise Exception(f"U2Net background removal failed: {str(e)}")

if __name__ == "__main__":
    # Test the service
    print("Testing U2Net Background Removal Service...")
    service = U2NetBGRemoval()
    print(f"Model loaded: {service.load_model()}")
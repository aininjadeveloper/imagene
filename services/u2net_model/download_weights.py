#!/usr/bin/env python3
"""
Download U2Net model weights if they don't exist
"""
import os
import requests
import logging

def download_u2net_weights():
    """Download U2Net weights from the official repository"""
    weights_dir = os.path.join(os.path.dirname(__file__), 'saved_models', 'u2net')
    os.makedirs(weights_dir, exist_ok=True)
    
    weight_file = os.path.join(weights_dir, 'u2net.pth')
    
    if os.path.exists(weight_file):
        logging.info("U2Net weights already exist")
        return True
    
    try:
        # URL for U2Net weights (official repository)
        url = "https://github.com/xuebinqin/U-2-Net/releases/download/v1.0.0/u2net.pth"
        
        logging.info("Downloading U2Net weights...")
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(weight_file, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        logging.info("U2Net weights downloaded successfully")
        return True
        
    except Exception as e:
        logging.error(f"Failed to download U2Net weights: {e}")
        return False

if __name__ == "__main__":
    download_u2net_weights()
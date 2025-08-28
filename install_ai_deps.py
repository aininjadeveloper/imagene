#!/usr/bin/env python3
"""
Custom installer for AI dependencies that bypasses uv dependency resolution conflicts.
This script directly installs diffusers and transformers using pip.
"""

import subprocess
import sys
import os

def run_command(cmd):
    """Run a command and return the result."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        print(f"Command: {cmd}")
        print(f"Exit code: {result.returncode}")
        if result.stdout:
            print(f"Output: {result.stdout}")
        if result.stderr:
            print(f"Error: {result.stderr}")
        return result.returncode == 0
    except Exception as e:
        print(f"Failed to run command {cmd}: {e}")
        return False

def main():
    """Install AI dependencies."""
    print("Installing AI dependencies: diffusers and transformers")
    
    # First, try to install with specific versions that should be compatible
    packages = [
        "diffusers==0.26.3",  # Older version compatible with current huggingface_hub
        "transformers==4.44.2",
        "accelerate>=0.20.0",  # Often needed for diffusers
        "safetensors>=0.3.0",  # Often needed for modern model loading
    ]
    
    # Try installing each package individually
    for package in packages:
        print(f"\nInstalling {package}...")
        if run_command(f"python -m pip install {package} --force-reinstall --no-deps"):
            print(f"✅ Successfully installed {package}")
        else:
            print(f"❌ Failed to install {package}")
            # Try without version constraint
            package_name = package.split("==")[0].split(">=")[0]
            print(f"Trying to install {package_name} without version constraint...")
            if run_command(f"python -m pip install {package_name} --force-reinstall --no-deps"):
                print(f"✅ Successfully installed {package_name}")
            else:
                print(f"❌ Failed to install {package_name}")
    
    # Install remaining dependencies for the packages
    print("\nInstalling missing dependencies...")
    dependencies = [
        "importlib-metadata",
        "regex!=2019.12.17", 
        "tokenizers>=0.19,<0.20",
        "psutil",
        "fastapi",
        "numpy>=2.0,<2.3",  # Fix numpy version conflict
        "huggingface_hub>=0.20.0,<1.0.0"  # Fix huggingface_hub compatibility
    ]
    
    for dep in dependencies:
        print(f"Installing {dep}...")
        if run_command(f"python -m pip install '{dep}' --force-reinstall"):
            print(f"✅ Successfully installed {dep}")
        else:
            print(f"❌ Failed to install {dep}")
    
    print("\nInstallation complete!")

if __name__ == "__main__":
    main()
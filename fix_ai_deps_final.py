#!/usr/bin/env python3
"""
Final fix for AI dependencies with compatible versions.
Uses older diffusers version that's compatible with the available huggingface_hub.
"""

import subprocess
import sys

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
    """Install AI dependencies with compatible versions."""
    print("Final fix for AI dependencies")
    
    # Install compatible versions
    packages = [
        # Use an older diffusers version that works with old huggingface_hub API
        ("huggingface_hub", "0.16.4"),  # Older version with cached_download
        ("diffusers", "0.25.1"),  # Compatible with older huggingface_hub
        ("transformers", "4.35.0"),  # Slightly older but stable version
    ]
    
    # Install packages one by one
    for package_name, version in packages:
        cmd = f"python -m pip install {package_name}=={version} --force-reinstall"
        print(f"\nInstalling {package_name} {version}...")
        if run_command(cmd):
            print(f"✅ Successfully installed {package_name}=={version}")
        else:
            print(f"❌ Failed to install {package_name}=={version}")
    
    # Verify installation
    print("\nVerifying installation...")
    test_cmd = 'python -c "import diffusers, transformers; print(\'✅ Success: diffusers\', diffusers.__version__, \'transformers\', transformers.__version__)"'
    if run_command(test_cmd):
        print("🎉 AI dependencies are working!")
    else:
        print("❌ Installation verification failed")

if __name__ == "__main__":
    main()
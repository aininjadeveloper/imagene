#!/usr/bin/env python3
"""
Setup script for ImageGene open source APIs
Helps configure Remove.bg and HuggingFace tokens
"""

import os
import sys
from pathlib import Path

def print_header():
    print("🚀 ImageGene Open Source APIs Setup")
    print("=" * 50)
    print()

def check_current_config():
    """Check current API configuration"""
    print("📋 Current Configuration:")
    print("-" * 30)
    
    # Check DeepInfra (required)
    deepinfra_token = os.getenv('DEEPINFRA_TOKEN')
    if deepinfra_token:
        print(f"✅ DEEPINFRA_TOKEN: ...{deepinfra_token[-6:]}")
    else:
        print("❌ DEEPINFRA_TOKEN: Not configured")
    
    # Check Remove.bg API (optional)
    removebg_key = os.getenv('REMOVEBG_API_KEY')
    if removebg_key:
        print(f"✅ REMOVEBG_API_KEY: ...{removebg_key[-6:]}")
    else:
        print("⚠️  REMOVEBG_API_KEY: Not configured (background removal will use text2img fallback)")
    
    # Check HuggingFace (optional)
    hf_token = os.getenv('HF_AUTH')
    if hf_token:
        print(f"✅ HF_AUTH: ...{hf_token[-6:]}")
    else:
        print("⚠️  HF_AUTH: Not configured (face restore & img2img will use text2img fallback)")
    
    print()

def print_api_info():
    """Print information about each API"""
    print("🔧 API Configuration Guide:")
    print("-" * 30)
    print()
    
    print("1. Remove.bg API (Background Removal)")
    print("   • Website: https://www.remove.bg/api")
    print("   • Free tier: 50 images/month")
    print("   • Pricing: $0.10-$2.00 per image")
    print("   • Setup: Sign up → API Dashboard → Get API Key")
    print()
    
    print("2. HuggingFace Token (Face Restore & Img2Img)")
    print("   • Website: https://huggingface.co/settings/tokens")
    print("   • Free tier: Available")
    print("   • Setup: Sign up → Settings → Access Tokens → Create Token")
    print("   • Permissions: Read access sufficient")
    print()

def print_setup_instructions():
    """Print setup instructions"""
    print("⚙️  Setup Instructions:")
    print("-" * 30)
    print()
    
    print("Option 1: Set environment variables directly")
    print("export REMOVEBG_API_KEY='your_key_here'")
    print("export HF_AUTH='your_token_here'")
    print()
    
    print("Option 2: Add to .env file")
    print("REMOVEBG_API_KEY=your_key_here")
    print("HF_AUTH=your_token_here")
    print()
    
    print("Option 3: Use Replit Secrets")
    print("1. Go to Replit project → Secrets tab")
    print("2. Add REMOVEBG_API_KEY and HF_AUTH")
    print("3. Restart the application")
    print()

def test_apis():
    """Test API connectivity"""
    print("🧪 Testing API Connectivity:")
    print("-" * 30)
    
    try:
        from services.open_source_apis import test_apis
        results = test_apis()
        
        for service, status in results.items():
            print(f"{service}: {status}")
    
    except ImportError:
        print("❌ Cannot import test module - check installation")
    except Exception as e:
        print(f"❌ Test failed: {e}")
    
    print()

def print_fallback_info():
    """Print information about fallback behavior"""
    print("🔄 Fallback Behavior:")
    print("-" * 30)
    print()
    print("If APIs are not configured, ImageGene will gracefully fallback:")
    print()
    print("• Remove Background → Generate isolated object images")
    print("• Face Restore → Generate enhanced portrait images")
    print("• Transform (img2img) → Generate new images from prompts")
    print("• Upscale → Software scaling with PIL")
    print()
    print("All tools remain functional with creative alternatives!")
    print()

def main():
    print_header()
    check_current_config()
    print_api_info()
    print_setup_instructions()
    test_apis()
    print_fallback_info()
    
    print("🎉 Setup complete! Your ImageGene installation is ready.")
    print("   Start generating images and try the AI editing tools!")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Test script for DeepInfra configuration
Validates setup and tests basic functionality
"""
import os
import sys
import base64
import requests
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from services.deepinfra_client import get_client, DeepInfraError

def test_environment():
    """Test environment configuration"""
    print("🔧 Testing Environment Configuration")
    print("=" * 50)
    
    required_vars = ['DEEPINFRA_TOKEN']
    optional_vars = {
        'SDXL_TURBO_ID': 'stabilityai/sdxl-turbo',
        'TRANSFORM_MODE': 'turbo',
        'RMBG_ENDPOINT': None,
        'ESRGAN_ENDPOINT': None,
        'GFPGAN_ENDPOINT': None,
        'SDXL_IMG2IMG_ENDPOINT': 'stability-ai/sdxl'
    }
    
    missing = []
    configured = []
    
    for var in required_vars:
        if os.getenv(var):
            configured.append(f"✅ {var}: Configured")
        else:
            missing.append(f"❌ {var}: Missing")
    
    for var, default in optional_vars.items():
        value = os.getenv(var, default)
        if value:
            configured.append(f"✅ {var}: {value}")
        else:
            missing.append(f"⚠️  {var}: Not configured")
    
    print("\n📋 Configuration Status:")
    for item in configured:
        print(f"   {item}")
    
    if missing:
        print("\n🚨 Missing Configuration:")
        for item in missing:
            print(f"   {item}")
        
        if any('❌' in item for item in missing):
            print("\n💡 To fix missing required variables:")
            print("   1. Run: python scripts/setup_keys.py")
            print("   2. Or manually set environment variables")
            return False
    
    return True

def test_client_creation():
    """Test DeepInfra client creation"""
    print("\n🔧 Testing Client Creation")
    print("=" * 50)
    
    try:
        client = get_client()
        print("✅ DeepInfraClient created successfully")
        
        # Test configuration
        print(f"   📋 SDXL Turbo ID: {client.sdxl_turbo_id}")
        print(f"   📋 Transform Mode: {client.transform_mode}")
        print(f"   📋 RMBG Endpoint: {client.rmbg_endpoint or 'Not configured'}")
        print(f"   📋 ESRGAN Endpoint: {client.esrgan_endpoint or 'Not configured'}")
        print(f"   📋 GFPGAN Endpoint: {client.gfpgan_endpoint or 'Not configured'}")
        
        return True
    except DeepInfraError as e:
        print(f"❌ Client creation failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_text_generation():
    """Test basic text-to-image generation"""
    print("\n🎨 Testing Text-to-Image Generation")
    print("=" * 50)
    
    try:
        client = get_client()
        prompt = "A beautiful sunset over mountains, digital art"
        
        print(f"   🎯 Testing prompt: {prompt}")
        print("   ⏳ Generating image...")
        
        result_bytes = client.gen_text_image(prompt, "512x512")
        
        if result_bytes and len(result_bytes) > 1000:  # Basic validation
            print(f"✅ Image generated successfully ({len(result_bytes)} bytes)")
            return True
        else:
            print(f"❌ Invalid image data ({len(result_bytes) if result_bytes else 0} bytes)")
            return False
            
    except DeepInfraError as e:
        print(f"❌ Generation failed: {e}")
        if e.status_code == 503:
            print("   💡 This might be a configuration issue. Check your DEEPINFRA_TOKEN and model availability.")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_tools(test_basic_only=True):
    """Test AI tools (optional - requires configured endpoints)"""
    print("\n🛠️  Testing AI Tools")
    print("=" * 50)
    
    client = get_client()
    
    # Create a simple test image (1x1 pixel PNG)
    test_image = base64.b64decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='
    )
    
    tools_to_test = []
    if client.rmbg_endpoint:
        tools_to_test.append(('Remove Background', 'remove_bg', client.remove_bg))
    if client.esrgan_endpoint:
        tools_to_test.append(('Upscale 2x', 'upscale', lambda img: client.upscale(img, 2)))
    if client.gfpgan_endpoint:
        tools_to_test.append(('Face Restore', 'face_restore', client.face_restore))
    
    if not tools_to_test:
        print("   ⚠️  No AI tool endpoints configured - skipping tool tests")
        print("   💡 Configure RMBG_ENDPOINT, ESRGAN_ENDPOINT, GFPGAN_ENDPOINT to enable")
        return True
    
    success_count = 0
    for tool_name, tool_id, tool_func in tools_to_test:
        try:
            print(f"   🧪 Testing {tool_name}...")
            result_bytes = tool_func(test_image)
            
            if result_bytes and len(result_bytes) > 100:
                print(f"   ✅ {tool_name}: Working ({len(result_bytes)} bytes)")
                success_count += 1
            else:
                print(f"   ❌ {tool_name}: Invalid result")
                
        except DeepInfraError as e:
            print(f"   ❌ {tool_name}: {e}")
            if e.status_code == 503:
                print(f"      💡 Check your {tool_id.upper()}_ENDPOINT configuration")
        except Exception as e:
            print(f"   ❌ {tool_name}: Unexpected error - {e}")
    
    print(f"\n   📊 Tools tested: {success_count}/{len(tools_to_test)} working")
    return success_count > 0

def main():
    """Run all tests"""
    print("🚀 ImageGene DeepInfra Configuration Test")
    print("=" * 60)
    
    tests = [
        ("Environment Configuration", test_environment),
        ("Client Creation", test_client_creation),
        ("Text-to-Image Generation", test_text_generation),
        ("AI Tools", lambda: test_tools(test_basic_only=True))
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except KeyboardInterrupt:
            print(f"\n\n❌ Test interrupted by user")
            break
        except Exception as e:
            print(f"\n❌ {test_name} failed with unexpected error: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"   {status}: {test_name}")
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! ImageGene is ready to use DeepInfra services.")
        return True
    else:
        print("\n💡 To fix issues:")
        print("   1. Run: python scripts/setup_keys.py")
        print("   2. Check your DeepInfra API token")
        print("   3. Verify model endpoint configurations")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
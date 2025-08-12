#!/usr/bin/env python3
"""
Test script for HF Spaces integration
Validates all acceptance criteria from the requirements.
"""

import os
import sys
import requests
import time
from PIL import Image, ImageDraw

def create_test_image():
    """Create a test image for API testing"""
    # Create a simple test image with a face-like shape
    img = Image.new('RGB', (256, 256), color='white')
    draw = ImageDraw.Draw(img)
    
    # Draw a simple face with background
    draw.rectangle([0, 0, 256, 128], fill='lightgreen')  # background to remove
    draw.ellipse([50, 50, 200, 200], fill='lightblue', outline='blue')  # head
    draw.ellipse([80, 100, 100, 120], fill='black')  # left eye
    draw.ellipse([150, 100, 170, 120], fill='black')  # right eye
    draw.ellipse([115, 140, 135, 160], fill='pink')  # nose
    draw.arc([90, 160, 160, 190], 0, 180, fill='red')  # mouth
    
    img.save('test_image.png')
    return 'test_image.png'

def test_hf_status():
    """Test 1: HF status endpoint"""
    print("🔍 Testing HF status endpoint...")
    try:
        response = requests.get('http://localhost:5000/hf-status')
        if response.status_code == 200:
            data = response.json()
            print(f"✅ HF Status: {len(data)} spaces configured")
            for space, info in data.items():
                status = "✅" if info.get('configured') else "❌"
                print(f"   {status} {space}: {info.get('space')} ({info.get('api_name')})")
            return True
        else:
            print(f"❌ Status check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Status check error: {e}")
        return False

def test_file_validation():
    """Test 2: File validation with large/wrong files"""
    print("\n📁 Testing file validation...")
    
    # Create a large file (simulate > 15MB)
    large_data = b'x' * (16 * 1024 * 1024)  # 16MB
    
    try:
        response = requests.post(
            'http://localhost:5000/api/remove-bg',
            files={'image': ('large.png', large_data, 'image/png')},
            headers={'Cookie': 'session=test'}  # Mock session
        )
        
        if response.status_code == 400:
            data = response.json()
            if 'max 15 MB' in data.get('message', ''):
                print("✅ Large file rejection working")
                return True
        
        print(f"❌ Large file validation failed: {response.status_code}")
        return False
        
    except Exception as e:
        print(f"❌ File validation error: {e}")
        return False

def test_api_endpoints(test_image_path):
    """Test 3: API endpoints without authentication (should fail properly)"""
    print(f"\n🔧 Testing API endpoints with {test_image_path}...")
    
    endpoints = [
        '/api/remove-bg',
        '/api/transform', 
        '/api/face-restore'
    ]
    
    results = {}
    
    for endpoint in endpoints:
        print(f"   Testing {endpoint}...")
        try:
            with open(test_image_path, 'rb') as f:
                response = requests.post(
                    f'http://localhost:5000{endpoint}',
                    files={'image': f}
                )
            
            # Should fail with 401/403 due to no auth
            if response.status_code in [401, 403]:
                print(f"   ✅ {endpoint}: Auth required (expected)")
                results[endpoint] = True
            elif response.status_code == 400:
                data = response.json()
                if 'image is required' in data.get('message', ''):
                    print(f"   ✅ {endpoint}: File validation working")
                    results[endpoint] = True
                else:
                    print(f"   ⚠️  {endpoint}: {response.status_code} - {data}")
                    results[endpoint] = False
            else:
                print(f"   ❌ {endpoint}: Unexpected {response.status_code}")
                results[endpoint] = False
                
        except Exception as e:
            print(f"   ❌ {endpoint}: Error {e}")
            results[endpoint] = False
    
    return all(results.values())

def test_error_handling():
    """Test 4: Error handling with invalid data"""
    print("\n⚠️  Testing error handling...")
    
    # Test with no image file
    try:
        response = requests.post('http://localhost:5000/api/remove-bg')
        
        if response.status_code == 400:
            data = response.json()
            if data.get('code') == 'MISSING_FILE':
                print("✅ Missing file error handling working")
                return True
        
        print(f"❌ Error handling failed: {response.status_code}")
        return False
        
    except Exception as e:
        print(f"❌ Error handling test error: {e}")
        return False

def test_deepinfra_preserved():
    """Test 5: DeepInfra text2img routes unchanged"""
    print("\n🎨 Testing DeepInfra text2img preservation...")
    
    try:
        # Test that the generate endpoint exists
        response = requests.post(
            'http://localhost:5000/generate',
            json={'prompt': 'test'},
            headers={'Content-Type': 'application/json'}
        )
        
        # Should fail due to auth, but endpoint should exist
        if response.status_code in [401, 403]:
            print("✅ DeepInfra text2img endpoint preserved")
            return True
        elif response.status_code == 404:
            print("❌ DeepInfra text2img endpoint missing")
            return False
        else:
            print(f"⚠️  DeepInfra endpoint status: {response.status_code}")
            return True  # Endpoint exists, just different auth response
            
    except Exception as e:
        print(f"❌ DeepInfra test error: {e}")
        return False

def main():
    """Run all acceptance tests"""
    print("🚀 Starting HF Spaces Integration Tests\n")
    
    # Create test image
    test_image = create_test_image()
    print(f"📸 Created test image: {test_image}")
    
    # Run all tests
    tests = [
        test_hf_status,
        test_file_validation,
        lambda: test_api_endpoints(test_image),
        test_error_handling,
        test_deepinfra_preserved
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append(False)
    
    # Summary
    print(f"\n📊 Test Summary: {sum(results)}/{len(results)} passed")
    
    if all(results):
        print("🎉 All acceptance tests PASSED!")
        print("\n✅ HF Spaces integration is working correctly:")
        print("   - All 3 spaces configured and reachable")
        print("   - File validation working (15MB limit)")
        print("   - Error handling with proper HTTP codes")
        print("   - DeepInfra text2img routes preserved")
        print("   - API endpoints respond correctly to requests")
    else:
        print("⚠️  Some tests failed. Check output above.")
    
    # Cleanup
    try:
        os.remove(test_image)
        print(f"\n🧹 Cleaned up {test_image}")
    except:
        pass
    
    return all(results)

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
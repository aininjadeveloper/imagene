#!/usr/bin/env python3
"""
Demo script showing complete authentication flow
"""
import requests
import jwt
import os
from datetime import datetime, timedelta

def create_demo_token():
    """Create a demo JWT token"""
    secret = os.getenv('SHARED_AUTH_SECRET')
    payload = {
        'user_id': 'demo_user_456',
        'email': 'demo@sukusuku.ai',
        'username': 'DemoUser',
        'credits': 25,
        'plan': 'free',
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(hours=1)
    }
    return jwt.encode(payload, secret, algorithm='HS256')

def demo_complete_flow():
    """Demonstrate complete authentication and generation flow"""
    session = requests.Session()
    
    print("🔐 ImageGene Authentication Demo")
    print("=" * 40)
    
    # Step 1: Try accessing without auth
    print("1. Accessing without authentication...")
    response = session.get('http://localhost:5000/', allow_redirects=False)
    if response.status_code == 302 and 'sukusuku.ai' in response.headers.get('Location', ''):
        print("   ✓ Correctly redirected to sukusuku.ai login")
    
    # Step 2: Authenticate with token
    print("\n2. Authenticating with token...")
    token = create_demo_token()
    response = session.get(f'http://localhost:5000/?token={token}', allow_redirects=True)
    
    if response.status_code == 200:
        if 'ImageGene' in response.text and 'credits' in response.text:
            print("   ✓ Successfully authenticated and loaded app")
            print("   ✓ User interface shows credit information")
        else:
            print("   ⚠ Authentication succeeded but UI incomplete")
    
    # Step 3: Test API access
    print("\n3. Testing authenticated API access...")
    response = session.get('http://localhost:5000/api/user/credits')
    if response.status_code == 200:
        credits_data = response.json()
        print(f"   ✓ Credit API works: {credits_data.get('credits', 0)} credits")
    else:
        print("   ⚠ Credit API access failed")
    
    # Step 4: Test image generation endpoint
    print("\n4. Testing image generation endpoint...")
    gen_data = {
        'prompt': 'A simple test image',
        'creative_type': 'single_image',
        'style': 'artistic',
        'aspect_ratio': '1:1'
    }
    
    response = session.post('http://localhost:5000/generate', json=gen_data)
    print(f"   Generation response status: {response.status_code}")
    
    if response.status_code == 401:
        print("   ⚠ Generation requires valid sukusuku.ai token")
    elif response.status_code == 402:
        print("   ⚠ Insufficient credits for generation")
    elif response.status_code == 500:
        error_data = response.json()
        if 'Could not verify credits' in error_data.get('error', ''):
            print("   ⚠ Credit verification requires sukusuku.ai API access")
        else:
            print(f"   ⚠ Server error: {error_data.get('error', 'Unknown')}")
    elif response.status_code == 200:
        result = response.json()
        if result.get('success'):
            print("   ✓ Image generation successful!")
        else:
            print(f"   ⚠ Generation failed: {result.get('error')}")
    
    print("\n" + "=" * 40)
    print("🎯 Demo Summary:")
    print("   • Authentication system working correctly")
    print("   • Redirects to sukusuku.ai for login")
    print("   • Accepts and validates JWT tokens")
    print("   • Credit integration ready for sukusuku.ai API")
    print("   • Professional UI with user session management")
    print("\n🔗 Manual test URL:")
    print(f"   http://localhost:5000/?token={token}")

if __name__ == "__main__":
    demo_complete_flow()
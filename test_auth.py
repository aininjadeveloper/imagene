#!/usr/bin/env python3
"""
Test script to verify authentication system is working
"""
import requests
import jwt
import os
from datetime import datetime, timedelta

def create_test_token():
    """Create a valid test JWT token"""
    secret = os.getenv('SHARED_AUTH_SECRET', 'shared-secret-key')
    payload = {
        'user_id': 'test_user_123',
        'email': 'test@sukusuku.ai',
        'username': 'TestUser',
        'credits': 50,
        'plan': 'pro',
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, secret, algorithm='HS256')

def test_unauthenticated_access():
    """Test that unauthenticated access redirects to sukusuku.ai"""
    response = requests.get('http://localhost:5000/', allow_redirects=False)
    if response.status_code == 302:
        redirect_url = response.headers.get('Location')
        if 'sukusuku.ai/login' in redirect_url:
            print("✓ Unauthenticated redirect works correctly")
            return True
    print("✗ Unauthenticated redirect failed")
    return False

def test_authenticated_access():
    """Test that authenticated access works with valid token"""
    token = create_test_token()
    
    # Test token in URL parameter
    response = requests.get(f'http://localhost:5000/?token={token}', allow_redirects=False)
    print(f"Response status: {response.status_code}")
    print(f"Response headers: {dict(response.headers)}")
    
    if response.status_code == 302:
        redirect_url = response.headers.get('Location')
        if redirect_url == 'http://localhost:5000/':
            print("✓ Token authentication and clean redirect works")
            return True
    elif response.status_code == 200:
        if 'ImageGene' in response.text:
            print("✓ Token authentication works - app loaded")
            return True
    
    print("✗ Token authentication failed")
    return False

def test_api_endpoints():
    """Test API endpoints work correctly"""
    response = requests.get('http://localhost:5000/health')
    if response.status_code == 200:
        data = response.json()
        if data.get('service') == 'ImageGene':
            print("✓ Health endpoint works correctly")
            return True
    print("✗ Health endpoint failed")
    return False

if __name__ == "__main__":
    print("Testing ImageGene Authentication System")
    print("=" * 40)
    
    tests = [
        test_api_endpoints,
        test_unauthenticated_access,
        test_authenticated_access
    ]
    
    passed = 0
    for test in tests:
        if test():
            passed += 1
        print()
    
    print(f"Tests passed: {passed}/{len(tests)}")
    
    if passed == len(tests):
        print("🎉 Authentication system working correctly!")
        print("\nTo test manually:")
        token = create_test_token()
        print(f"Visit: http://localhost:5000/?token={token}")
    else:
        print("❌ Some tests failed - check configuration")
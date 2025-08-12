#!/usr/bin/env python3
"""
Simple JWT Authentication Test for ImageGene
"""

import jwt
import time
import os
import requests
import sys

def test_jwt_auth():
    """Test JWT authentication endpoints"""
    
    # Get secret from environment
    SHARED_AUTH_SECRET = os.getenv('SHARED_AUTH_SECRET')
    if not SHARED_AUTH_SECRET:
        print("❌ SHARED_AUTH_SECRET not found in environment")
        return False
    
    print("🔐 JWT Authentication Test")
    print("=" * 40)
    print(f"✅ Secret loaded: {len(SHARED_AUTH_SECRET)} characters")
    
    # Generate test token
    payload = {
        'sub': 'test_user_123',
        'email': 'test@sukusuku.ai',
        'firstName': 'Test',
        'lastName': 'User',
        'imagegeneCredits': 100,
        'aud': 'imagegene',
        'iss': 'sukusuku',
        'exp': int(time.time()) + 3600,
        'iat': int(time.time())
    }
    
    try:
        token = jwt.encode(payload, SHARED_AUTH_SECRET, algorithm='HS256')
        print(f"✅ Generated JWT token: {token[:50]}...")
    except Exception as e:
        print(f"❌ Failed to generate token: {e}")
        return False
    
    # Test authentication endpoints
    headers = {'Authorization': f'Bearer {token}'}
    
    endpoints = [
        '/api/auth/status',
        '/api/auth/user'
    ]
    
    for endpoint in endpoints:
        url = f'http://localhost:5000{endpoint}'
        print(f"\n🔒 Testing {endpoint}")
        
        try:
            response = requests.get(url, headers=headers, timeout=15)
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    print(f"   ✅ Success: {data.get('message', 'Authenticated')}")
                    if 'user' in data:
                        user = data['user']
                        print(f"   👤 User: {user.get('firstName', 'N/A')} {user.get('lastName', 'N/A')}")
                        print(f"   💰 Credits: {user.get('imagegeneCredits', 'N/A')}")
                except:
                    print(f"   ✅ Raw response: {response.text[:100]}...")
            else:
                print(f"   ❌ Failed: {response.text[:200]}")
                
        except requests.exceptions.Timeout:
            print(f"   ⏰ Timeout - server may be busy")
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    return True

if __name__ == '__main__':
    success = test_jwt_auth()
    sys.exit(0 if success else 1)
#!/usr/bin/env python3
"""
Test script for JWT authentication
This script demonstrates how your main site should generate JWT tokens for ImageGene
"""

import jwt
import time
import os
import requests
from dotenv import load_dotenv

load_dotenv()

# JWT Configuration
SHARED_AUTH_SECRET = os.getenv("SHARED_AUTH_SECRET")
JWT_ALG = os.getenv("JWT_ALG", "HS256")
IMAGEGENE_URL = "http://localhost:5000"

def create_test_token(user_id="test_user_123", email="test@sukusuku.ai", credits=100):
    """Create a test JWT token (simulating what your main site would do)"""
    
    if not SHARED_AUTH_SECRET:
        print("❌ SHARED_AUTH_SECRET not found in environment")
        print("Please set it in your .env file or Replit secrets")
        return None
    
    # Token payload (claims)
    payload = {
        "sub": user_id,                    # User ID (required)
        "email": email,                    # User email
        "firstName": "Test",               # User first name
        "lastName": "User",                # User last name
        "imagegeneCredits": credits,       # Available credits
        "aud": "imagegene",               # Audience (required)
        "iss": "sukusuku",                # Issuer (required)
        "exp": int(time.time()) + 3600,   # Expires in 1 hour (required)
        "iat": int(time.time())           # Issued at (optional)
    }
    
    # Create JWT token
    token = jwt.encode(payload, SHARED_AUTH_SECRET, algorithm=JWT_ALG)
    
    print(f"✅ Generated JWT token:")
    print(f"   Algorithm: {JWT_ALG}")
    print(f"   User ID: {user_id}")
    print(f"   Email: {email}")
    print(f"   Credits: {credits}")
    print(f"   Expires: {time.ctime(payload['exp'])}")
    print(f"   Token: {token[:50]}...")
    
    return token

def test_protected_endpoint(token):
    """Test the protected API endpoint with JWT token"""
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    try:
        # Test auth status endpoint
        print("\n🔒 Testing protected endpoint...")
        response = requests.get(f"{IMAGEGENE_URL}/api/auth/status", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Authentication successful!")
            print(f"   Response: {data}")
        else:
            print(f"❌ Authentication failed: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        print("Make sure ImageGene is running on http://localhost:5000")

def main():
    print("🔐 JWT Authentication Test for ImageGene")
    print("=" * 50)
    
    # Create test token
    token = create_test_token()
    if not token:
        return
    
    # Test the token
    test_protected_endpoint(token)
    
    print("\n📋 Integration Instructions:")
    print("=" * 50)
    print("To integrate with your main site:")
    print("1. Use the same SHARED_AUTH_SECRET in both applications")
    print("2. Generate tokens with the payload structure shown above")
    print("3. Include 'Authorization: Bearer <token>' header in requests")
    print("4. Ensure aud='imagegene' and iss='sukusuku' in all tokens")

if __name__ == "__main__":
    main()
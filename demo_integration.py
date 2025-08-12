#!/usr/bin/env python3
"""
Demo Integration Script - How to integrate ImageGene with your main site
This shows the complete JWT authentication flow
"""

import jwt
import time
import os
import requests
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Configuration
SHARED_AUTH_SECRET = os.getenv("SHARED_AUTH_SECRET")
if not SHARED_AUTH_SECRET:
    # Use the generated secret for demo
    SHARED_AUTH_SECRET = "6f0b38a057b78978df65c7486d5d6a8c4de09f61c37934d7ebe3f7637458b7a9fc694a39508cefada1243d7945c3d0e3b46563d63659d64d5f5ffc1170bcce6d"

IMAGEGENE_URL = "http://localhost:5000"

def create_jwt_token(user_id, email, first_name, last_name, credits):
    """Create JWT token for ImageGene (what your main site should do)"""
    
    payload = {
        "sub": user_id,                    # User ID (required)
        "email": email,                    # User email  
        "firstName": first_name,           # User first name
        "lastName": last_name,             # User last name
        "imagegeneCredits": credits,       # Available credits
        "aud": "imagegene",               # Audience (required)
        "iss": "sukusuku",                # Issuer (required)
        "exp": int(time.time()) + 3600,   # Expires in 1 hour (required)
        "iat": int(time.time())           # Issued at
    }
    
    return jwt.encode(payload, SHARED_AUTH_SECRET, algorithm="HS256")

def test_authentication():
    """Test the JWT authentication flow"""
    
    print("🔐 Testing JWT Authentication Integration")
    print("=" * 50)
    
    # Create test token (simulating your main site)
    user_data = {
        "user_id": "user_abc123",
        "email": "john.doe@sukusuku.ai", 
        "first_name": "John",
        "last_name": "Doe",
        "credits": 75
    }
    
    token = create_jwt_token(**user_data)
    print(f"✅ Created JWT token for user: {user_data['first_name']} {user_data['last_name']}")
    
    # Test protected endpoint
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        response = requests.get(f"{IMAGEGENE_URL}/api/auth/status", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Authentication successful!")
            print(f"   Authenticated as: {data['user']['email']}")
            print(f"   Credits available: {data['user']['imagegeneCredits']}")
            print(f"   User ID: {data['user']['id']}")
            
            # Test user endpoint
            user_response = requests.get(f"{IMAGEGENE_URL}/api/auth/user", headers=headers)
            if user_response.status_code == 200:
                print("✅ User data retrieval successful!")
            
        else:
            print(f"❌ Authentication failed: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Request failed: {e}")

def show_integration_example():
    """Show code examples for main site integration"""
    
    print("\n📋 Main Site Integration Examples")
    print("=" * 50)
    
    print("\n1. Node.js/Express Example:")
    print("""
// Generate JWT token for ImageGene
const jwt = require('jsonwebtoken');

const generateImageGeneToken = (user) => {
  const payload = {
    sub: user.id,
    email: user.email,
    firstName: user.firstName,
    lastName: user.lastName,
    imagegeneCredits: user.imagegeneCredits,
    aud: 'imagegene',
    iss: 'sukusuku',
    exp: Math.floor(Date.now()/1000) + 3600
  };
  
  return jwt.sign(payload, process.env.SHARED_AUTH_SECRET, {algorithm: 'HS256'});
};

// Redirect to ImageGene with token
app.get('/open-imagegene', (req, res) => {
  const token = generateImageGeneToken(req.user);
  res.redirect(`https://your-imagegene-url.replit.app?token=${token}`);
});
""")
    
    print("\n2. Python/Django Example:")
    print("""
import jwt
import time
from django.conf import settings

def generate_imagegene_token(user):
    payload = {
        'sub': str(user.id),
        'email': user.email,
        'firstName': user.first_name,
        'lastName': user.last_name,
        'imagegeneCredits': user.imagegene_credits,
        'aud': 'imagegene',
        'iss': 'sukusuku',
        'exp': int(time.time()) + 3600
    }
    
    return jwt.encode(payload, settings.SHARED_AUTH_SECRET, algorithm='HS256')

# View to redirect to ImageGene
def open_imagegene(request):
    token = generate_imagegene_token(request.user)
    return redirect(f'https://your-imagegene-url.replit.app?token={token}')
""")

if __name__ == "__main__":
    test_authentication()
    show_integration_example()
    
    print("\n🎯 Next Steps:")
    print("1. Set SHARED_AUTH_SECRET in both your main site and ImageGene")
    print("2. Generate JWT tokens with the payload structure shown above")
    print("3. Include tokens in Authorization header or URL parameter")
    print("4. ImageGene will automatically authenticate users and show their credit balance")
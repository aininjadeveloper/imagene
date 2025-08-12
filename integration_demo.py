#!/usr/bin/env python3
"""
JWT Authentication Integration Demo for ImageGene
Demonstrates how to integrate with sukusuku.ai main site
"""

import jwt
import time
import os
import requests
import json

def main_site_example():
    """Example of how your main sukusuku.ai site would generate tokens"""
    
    print("🌟 JWT Authentication Integration Demo")
    print("=" * 50)
    
    # This is what your main site would do
    SHARED_AUTH_SECRET = os.getenv('SHARED_AUTH_SECRET')
    
    # Example user data from your main site
    user_data = {
        'id': 'user_789',
        'email': 'alice@sukusuku.ai',
        'first_name': 'Alice',
        'last_name': 'Johnson',
        'imagegene_credits': 75
    }
    
    print(f"👤 Main Site User: {user_data['first_name']} {user_data['last_name']}")
    print(f"📧 Email: {user_data['email']}")
    print(f"💰 Credits: {user_data['imagegene_credits']}")
    
    # Generate JWT token (this happens on your main site)
    payload = {
        'sub': user_data['id'],
        'email': user_data['email'],
        'firstName': user_data['first_name'],
        'lastName': user_data['last_name'],
        'imagegeneCredits': user_data['imagegene_credits'],
        'aud': 'imagegene',  # Required
        'iss': 'sukusuku',   # Required
        'exp': int(time.time()) + 3600,  # 1 hour expiry
        'iat': int(time.time())
    }
    
    token = jwt.encode(payload, SHARED_AUTH_SECRET, algorithm='HS256')
    print(f"\n🔐 Generated Token: {token[:50]}...")
    
    # Test ImageGene authentication
    print(f"\n🚀 Testing ImageGene Integration...")
    
    headers = {'Authorization': f'Bearer {token}'}
    
    # Test status endpoint
    try:
        response = requests.get('http://localhost:5000/api/auth/status', headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Authentication Status: {data['message']}")
            user = data['user']
            print(f"   User: {user['firstName']} {user['lastName']}")
            print(f"   Email: {user['email']}")
            print(f"   Credits: {user['imagegeneCredits']}")
        else:
            print(f"❌ Authentication failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Connection error: {e}")
    
    print(f"\n🔗 Integration URL Example:")
    print(f"https://your-imagegene-url.replit.app?token={token}")
    
    print(f"\n📋 Main Site Integration Code:")
    print(f"""
// Node.js/Express example
app.get('/open-imagegene', (req, res) => {{
    const token = generateImageGeneToken(req.user);
    res.redirect(`https://your-imagegene-url.replit.app?token=${{token}}`);
}});

// Python/Django example  
def open_imagegene(request):
    token = generate_imagegene_token(request.user)
    return redirect(f'https://your-imagegene-url.replit.app?token={{token}}')
""")

if __name__ == '__main__':
    main_site_example()
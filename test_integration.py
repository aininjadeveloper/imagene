#!/usr/bin/env python3
"""
Test integration with corrected user data
"""
import jwt
import os
from datetime import datetime, timedelta

def create_real_user_token():
    """Create token with real user data from sukusuku.ai"""
    secret = os.getenv('SHARED_AUTH_SECRET')
    payload = {
        'user_id': 'developer_aim_001',
        'email': 'developeraimw@gmail.com',
        'username': 'developer aim',
        'first_name': 'developer',
        'last_name': 'aim',
        'imagegene_credits': 50,
        'plan': 'free',
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, secret, algorithm='HS256')

if __name__ == "__main__":
    token = create_real_user_token()
    print("Real user token:")
    print(token)
    print(f"\nTest URL: http://localhost:5000/?token={token}")
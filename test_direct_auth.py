#!/usr/bin/env python3
"""
Test direct authentication URL for real user data
"""

def create_test_url():
    """Create test URL with real user parameters"""
    base_url = "http://localhost:5000/"
    
    # Real user data as shown in the profile screenshot
    params = {
        'user_id': 'user_xy76CO',
        'username': 'sukusuku.ai User',
        'email': 'user@sukusuku.ai',
        'credits': '50',
        'token': 'test_auth_token_123'
    }
    
    url_params = '&'.join([f"{k}={v}" for k, v in params.items()])
    test_url = f"{base_url}?{url_params}"
    
    print("Test URL with real user data:")
    print(test_url)
    print("\nThis should show:")
    print("- Username: sukusuku.ai User")
    print("- Email: user@sukusuku.ai")
    print("- Credits: 50")
    print("- User ID: user_xy76CO")

if __name__ == "__main__":
    create_test_url()
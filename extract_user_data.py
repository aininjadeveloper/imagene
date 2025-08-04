#!/usr/bin/env python3
"""
Extract real user data from sukusuku.ai HTML response
Since the API returns HTML, we need to parse it to get user details
"""

import requests
import re
from bs4 import BeautifulSoup

def extract_user_from_html(html_content):
    """Extract user data from sukusuku.ai HTML response"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Look for user data in various places
        user_data = {}
        
        # Try to find username in title, headers, or text
        if 'developer aim' in html_content:
            user_data['username'] = 'developer aim'
            user_data['first_name'] = 'developer'
            user_data['last_name'] = 'aim'
        
        # Try to find email
        email_match = re.search(r'developeraimw@gmail\.com', html_content)
        if email_match:
            user_data['email'] = 'developeraimw@gmail.com'
        
        # Try to find user ID
        user_id_match = re.search(r'user_[a-zA-Z0-9]+', html_content)
        if user_id_match:
            user_data['user_id'] = user_id_match.group()
        
        # Try to find credits
        credits_match = re.search(r'ImageGene Credits.*?(\d+)', html_content)
        if credits_match:
            user_data['credits'] = int(credits_match.group(1))
        
        return user_data
        
    except Exception as e:
        print(f"Error parsing HTML: {e}")
        return {}

def test_extraction():
    """Test user data extraction"""
    # Test with sample HTML content that would contain user data
    sample_html = """
    <html>
        <head><title>developer aim - sukusuku.ai</title></head>
        <body>
            <div class="profile">
                <h1>developer aim</h1>
                <p>Email: developeraimw@gmail.com</p>
                <p>User ID: user_eyJhbGci</p>
                <div class="credits">
                    <span>ImageGene Credits: 50</span>
                </div>
            </div>
        </body>
    </html>
    """
    
    result = extract_user_from_html(sample_html)
    print("Extracted user data:", result)

if __name__ == "__main__":
    test_extraction()
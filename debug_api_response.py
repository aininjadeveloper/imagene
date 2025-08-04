#!/usr/bin/env python3
"""
Debug script to analyze sukusuku.ai API responses and extract real user data
"""

import requests
import re
from bs4 import BeautifulSoup

def analyze_api_response():
    """Analyze the actual API response from sukusuku.ai"""
    try:
        url = "https://c1ba9609-94a3-4895-8d7d-a2f5a0c196c7-00-1q7j60lf4r7la.riker.replit.dev/api/user/me"
        response = requests.get(url, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type')}")
        print(f"Response Length: {len(response.text)}")
        print("\n" + "="*50 + "\n")
        
        # Look for user data patterns in the HTML
        html_content = response.text
        
        # Extract potential usernames
        username_patterns = [
            r'"username":\s*"([^"]+)"',
            r'<.*?username.*?>([^<]+)</.*?>',
            r'username:\s*["\']([^"\']+)["\']',
            r'name:\s*["\']([^"\']+)["\']'
        ]
        
        print("Looking for usernames:")
        for pattern in username_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            if matches:
                print(f"  Pattern '{pattern}': {matches}")
        
        # Extract potential emails
        email_patterns = [
            r'"email":\s*"([^"]+)"',
            r'<.*?email.*?>([^<]+)</.*?>',
            r'email:\s*["\']([^"\']+)["\']',
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        ]
        
        print("\nLooking for emails:")
        for pattern in email_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            if matches:
                print(f"  Pattern '{pattern}': {matches}")
        
        # Extract potential user IDs
        user_id_patterns = [
            r'"id":\s*"([^"]+)"',
            r'"user_id":\s*"([^"]+)"',
            r'user_[a-zA-Z0-9]+',
            r'"sub":\s*"([^"]+)"'
        ]
        
        print("\nLooking for user IDs:")
        for pattern in user_id_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            if matches:
                print(f"  Pattern '{pattern}': {matches}")
        
        # Look for JavaScript objects containing user data
        js_patterns = [
            r'window\.__INITIAL_STATE__\s*=\s*({.*?});',
            r'window\.user\s*=\s*({.*?});',
            r'const\s+user\s*=\s*({.*?});',
            r'var\s+user\s*=\s*({.*?});'
        ]
        
        print("\nLooking for JavaScript user objects:")
        for pattern in js_patterns:
            matches = re.findall(pattern, html_content, re.DOTALL)
            if matches:
                print(f"  Found JS object: {matches[0][:200]}...")
        
        # Show a sample of the HTML content
        print(f"\nFirst 500 characters of response:")
        print(html_content[:500])
        
        print(f"\nLast 500 characters of response:")
        print(html_content[-500:])
        
    except Exception as e:
        print(f"Error analyzing API response: {e}")

if __name__ == "__main__":
    analyze_api_response()
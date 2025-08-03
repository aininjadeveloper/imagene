#!/usr/bin/env python3
"""
Test script to understand the sukusuku.ai API responses
"""
import requests

def test_api_endpoints():
    base_url = "https://c1ba9609-94a3-4895-8d7d-a2f5a0c196c7-00-1q7j60lf4r7la.riker.replit.dev"
    
    endpoints = [
        "/api/auth/validate",
        "/api/users/1/credits",
        "/api/users/developer/credits"
    ]
    
    for endpoint in endpoints:
        print(f"\n=== Testing {endpoint} ===")
        try:
            response = requests.get(f"{base_url}{endpoint}", timeout=5)
            print(f"Status: {response.status_code}")
            print(f"Content-Type: {response.headers.get('Content-Type')}")
            print(f"Content length: {len(response.content)}")
            
            # Try to parse as JSON
            try:
                json_data = response.json()
                print(f"JSON keys: {list(json_data.keys()) if isinstance(json_data, dict) else 'Not a dict'}")
            except:
                print("Response is not JSON")
                print(f"First 200 chars: {response.text[:200]}")
                
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    test_api_endpoints()
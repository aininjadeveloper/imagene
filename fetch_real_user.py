#!/usr/bin/env python3
"""
Fetch real user data directly from sukusuku.ai account page
"""

import requests
import re
from bs4 import BeautifulSoup

def get_real_user_data():
    """Get actual user data from sukusuku.ai account page"""
    try:
        # First, try the account page which should have the real user info
        account_url = "https://c1ba9609-94a3-4895-8d7d-a2f5a0c196c7-00-1q7j60lf4r7la.riker.replit.dev/account"
        response = requests.get(account_url, timeout=10)
        
        if response.status_code == 200:
            html = response.text
            soup = BeautifulSoup(html, 'html.parser')
            
            # Look for user profile information
            user_data = {}
            
            # Check for profile information section
            profile_section = soup.find('div', string=re.compile('Profile Information', re.I))
            if profile_section:
                parent = profile_section.find_parent()
                if parent:
                    # Look for name fields
                    name_inputs = parent.find_all('input', {'name': re.compile('name|first|last', re.I)})
                    for inp in name_inputs:
                        if inp.get('value'):
                            if 'first' in inp.get('name', '').lower():
                                user_data['first_name'] = inp['value']
                            elif 'last' in inp.get('name', '').lower():
                                user_data['last_name'] = inp['value']
                            else:
                                user_data['username'] = inp['value']
                    
                    # Look for email field
                    email_input = parent.find('input', {'type': 'email'})
                    if email_input and email_input.get('value'):
                        user_data['email'] = email_input['value']
            
            # Alternative: Look for text content that shows user info
            text_content = soup.get_text()
            
            # Find email addresses
            emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text_content)
            real_emails = [e for e in emails if not any(x in e.lower() for x in ['example', 'noreply', 'support', 'admin'])]
            if real_emails and not user_data.get('email'):
                user_data['email'] = real_emails[0]
            
            # Look for h1, h2 tags that might contain user name
            headers = soup.find_all(['h1', 'h2', 'h3'])
            for header in headers:
                text = header.get_text().strip()
                if len(text) > 2 and len(text) < 50 and ' ' in text:
                    # Might be a user name
                    if not any(x in text.lower() for x in ['dashboard', 'account', 'profile', 'welcome', 'sukusuku']):
                        user_data['username'] = text
                        break
            
            print(f"Found user data: {user_data}")
            return user_data
            
    except Exception as e:
        print(f"Error fetching user data: {e}")
    
    return {}

if __name__ == "__main__":
    get_real_user_data()
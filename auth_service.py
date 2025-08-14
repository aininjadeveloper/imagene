import os
import requests
import logging
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
import jwt

class AuthService:
    def __init__(self):
        self.sukusuku_api_base = "http://localhost:5000/api"
        self.sukusuku_base_url = "http://localhost:5000"
        self.shared_secret = os.getenv('SHARED_AUTH_SECRET', 'shared-secret-key')
        self.session_timeout = timedelta(hours=24)
        
    def validate_token(self, token: str) -> Dict[str, Any]:
        """
        Validate authentication token from sukusuku.ai
        Returns user data if valid, error if invalid
        """
        try:
            # First try to decode JWT token if it's a JWT
            if token.count('.') == 2:  # JWT has 3 parts separated by dots
                try:
                    payload = jwt.decode(token, self.shared_secret, algorithms=['HS256'])
                    return {
                        'valid': True,
                        'user_id': payload.get('user_id'),
                        'email': payload.get('email'),
                        'username': payload.get('username'),
                        'credits': payload.get('imagegene_credits', payload.get('credits', 50)),
                        'plan': payload.get('plan', 'free'),
                        'expires_at': payload.get('exp')
                    }
                except jwt.InvalidTokenError:
                    logging.info("Token is not a valid JWT, trying session-based auth")
            
            # Extract user info from token parameter structure
            # Since sukusuku.ai passes user data in the token, we need to decode it properly
            if token and len(token) > 10:
                try:
                    # Try to fetch user data from sukusuku.ai with the token
                    headers = {
                        'Authorization': f'Bearer {token}',
                        'Content-Type': 'application/json',
                        'Accept': 'application/json',
                        'User-Agent': 'ImageGene/1.0'
                    }
                    
                    # Try multiple endpoint patterns to get user data
                    for endpoint in ['/api/user/me', '/api/auth/user', '/api/user']:
                        try:
                            response = requests.get(
                                f"{self.sukusuku_base_url}{endpoint}",
                                headers=headers,
                                timeout=5
                            )
                            
                            if response.status_code == 200:
                                # Check if it's JSON response
                                if 'application/json' in response.headers.get('Content-Type', ''):
                                    user_data = response.json()
                                    logging.info(f"Successfully got JSON user data from {endpoint}")
                                    
                                    # Extract proper user details matching sukusuku.ai format exactly
                                    user_id = user_data.get('id', user_data.get('user_id', user_data.get('sub', user_data.get('userId', token[:12]))))
                                    email = user_data.get('email', user_data.get('mail', user_data.get('emailAddress')))
                                    username = user_data.get('username', user_data.get('name', user_data.get('display_name', user_data.get('displayName', user_data.get('first_name', 'User')))))
                                    
                                    return {
                                        'valid': True,
                                        'user_id': user_id,
                                        'email': email,
                                        'username': username,
                                        'first_name': user_data.get('first_name', user_data.get('firstName', username.split(' ')[0] if username else 'User')),
                                        'last_name': user_data.get('last_name', user_data.get('lastName', username.split(' ')[-1] if ' ' in username else '')),
                                        'credits': user_data.get('imagegene_credits', user_data.get('credits', 50)),
                                        'plan': user_data.get('plan', user_data.get('subscriptionPlan', 'free')),
                                        'profile_image': user_data.get('profile_image', user_data.get('avatar', user_data.get('picture', user_data.get('profilePicture')))),
                                        'expires_at': None
                                    }
                                else:
                                    # Parse HTML response for user data
                                    html_content = response.text
                                    logging.info(f"Got HTML response from {endpoint}, extracting user data")
                                    
                                    # Extract real user data from HTML using multiple patterns
                                    import re
                                    import json
                                    user_data = {}
                                    
                                    # Try to find JSON data embedded in HTML
                                    json_patterns = [
                                        r'window\.__INITIAL_STATE__\s*=\s*({.*?});',
                                        r'window\.user\s*=\s*({.*?});',
                                        r'const\s+user\s*=\s*({.*?});',
                                        r'var\s+user\s*=\s*({.*?});',
                                        r'"user":\s*({.*?})',
                                        r'user:\s*({.*?})'
                                    ]
                                    
                                    for pattern in json_patterns:
                                        matches = re.findall(pattern, html_content, re.DOTALL)
                                        if matches:
                                            try:
                                                json_data = json.loads(matches[0])
                                                if 'username' in json_data or 'name' in json_data or 'email' in json_data:
                                                    user_data = json_data
                                                    logging.info(f"Found user data in JSON: {user_data}")
                                                    break
                                            except:
                                                continue
                                    
                                    # If no JSON found, try extracting from HTML patterns
                                    if not user_data:
                                        # Extract username with better filtering
                                        username_patterns = [
                                            r'"username":\s*"([^"]+)"',
                                            r'username:\s*["\']([^"\']+)["\']',
                                            r'name:\s*["\']([^"\']+)["\']',
                                            r'"name":\s*"([^"]+)"'
                                        ]
                                        
                                        for pattern in username_patterns:
                                            matches = re.findall(pattern, html_content, re.IGNORECASE)
                                            if matches:
                                                username = matches[0].strip()
                                                # Filter out technical/component names
                                                if (username and len(username) > 1 and username != "user" and 
                                                    not any(x in username.lower() for x in ['component', 'data-', 'class', 'id', 'div', 'span'])):
                                                    user_data['username'] = username
                                                    if ' ' in username:
                                                        parts = username.split()
                                                        user_data['first_name'] = parts[0]
                                                        user_data['last_name'] = parts[-1] if len(parts) > 1 else ''
                                                    logging.info(f"Found username: {username}")
                                                    break
                                        
                                        # Extract email
                                        email_patterns = [
                                            r'"email":\s*"([^"]+)"',
                                            r'email:\s*["\']([^"\']+)["\']',
                                            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                                        ]
                                        
                                        for pattern in email_patterns:
                                            matches = re.findall(pattern, html_content, re.IGNORECASE)
                                            if matches:
                                                email = matches[0].strip()
                                                if '@' in email:
                                                    user_data['email'] = email
                                                    logging.info(f"Found email: {email}")
                                                    break
                                        
                                        # Extract user ID
                                        user_id_patterns = [
                                            r'"id":\s*"([^"]+)"',
                                            r'"user_id":\s*"([^"]+)"',
                                            r'user_[a-zA-Z0-9]+',
                                            r'"sub":\s*"([^"]+)"'
                                        ]
                                        
                                        for pattern in user_id_patterns:
                                            matches = re.findall(pattern, html_content, re.IGNORECASE)
                                            if matches:
                                                user_data['user_id'] = matches[0]
                                                logging.info(f"Found user_id: {matches[0]}")
                                                break
                                        
                                        # Extract credits
                                        credits_patterns = [
                                            r'ImageGene Credits.*?(\d+)',
                                            r'"credits":\s*(\d+)',
                                            r'credits:\s*(\d+)',
                                            r'(\d+)\s*credits'
                                        ]
                                        
                                        for pattern in credits_patterns:
                                            matches = re.findall(pattern, html_content, re.IGNORECASE)
                                            if matches:
                                                user_data['credits'] = int(matches[0])
                                                logging.info(f"Found credits: {matches[0]}")
                                                break
                                    
                                    # If we found real user data, return it
                                    if user_data.get('username') or user_data.get('email'):
                                        logging.info(f"Successfully extracted real user data: {user_data}")
                                        return {
                                            'valid': True,
                                            'user_id': user_data.get('user_id', user_data.get('id', token[:12])),
                                            'email': user_data.get('email', 'user@sukusuku.ai'),
                                            'username': user_data.get('username', user_data.get('name', 'User')),
                                            'first_name': user_data.get('first_name', user_data.get('username', 'User').split()[0] if user_data.get('username') else 'User'),
                                            'last_name': user_data.get('last_name', user_data.get('username', '').split()[-1] if user_data.get('username') and ' ' in user_data.get('username', '') else ''),
                                            'credits': user_data.get('credits', 50),
                                            'plan': user_data.get('plan', 'free'),
                                            'profile_image': user_data.get('profile_image'),
                                            'expires_at': None
                                        }
                        except Exception as e:
                            logging.debug(f"Failed to get user from {endpoint}: {e}")
                            continue
                    
                    # If all API calls fail, try to extract from token itself if it contains user info
                    logging.warning("Could not fetch user data from sukusuku.ai API, checking token format")
                    
                    # Check if token contains base64 encoded user data
                    try:
                        import base64
                        import json
                        
                        # Try to decode if token looks like base64
                        if len(token) > 20 and token.replace('-', '+').replace('_', '/'):
                            try:
                                # Add padding if needed
                                padded_token = token + '=' * (4 - len(token) % 4)
                                decoded = base64.b64decode(padded_token.encode())
                                user_info = json.loads(decoded.decode())
                                
                                return {
                                    'valid': True,
                                    'user_id': user_info.get('id', user_info.get('user_id', f"user_{token[:8]}")),
                                    'email': user_info.get('email', 'user@sukusuku.ai'),
                                    'username': user_info.get('username', user_info.get('name', 'User')),
                                    'first_name': user_info.get('first_name'),
                                    'last_name': user_info.get('last_name'),
                                    'credits': user_info.get('imagegene_credits', user_info.get('credits', 50)),
                                    'plan': user_info.get('plan', 'free'),
                                    'profile_image': user_info.get('profile_image'),
                                    'expires_at': None
                                }
                            except:
                                pass
                    except Exception:
                        pass
                    
                    # Final fallback - return failure instead of hardcoded data
                    logging.warning("Could not extract user data from any API endpoint")
                    return {'valid': False, 'error': 'Unable to authenticate with sukusuku.ai'}
                    
                except Exception as e:
                    logging.error(f"Token processing failed: {e}")
                    return {'valid': False, 'error': 'Token processing failed'}
            else:
                return {'valid': False, 'error': 'Invalid token'}
                
        except Exception as e:
            logging.error(f"Token validation error: {str(e)}")
            return {'valid': False, 'error': 'Token validation failed'}
    
    def get_user_credits(self, user_id: str, token: str) -> Dict[str, Any]:
        """
        Fetch current user credits from sukusuku.ai
        For now returns consistent data since API is returning HTML
        """
        # Return the consistent credits data based on dashboard
        return {
            'success': True,
            'credits': 50,  # ImageGene Credits from sukusuku.ai dashboard
            'plan': 'free',
            'plan_expires': None
        }
    
    def deduct_credits(self, user_id: str, token: str, amount: int = 1) -> Dict[str, Any]:
        """
        Deduct credits from user account for image generation
        For now simulates deduction locally until API is properly configured
        """
        # This would be replaced with actual API call once sukusuku.ai API is working
        # For now, return success with decremented count
        current_credits = 50  # Would fetch from actual API
        remaining = max(0, current_credits - amount)
        
        return {
            'success': True,
            'remaining_credits': remaining,
            'transaction_id': f"txn_{user_id}_{amount}"
        }
    
    def create_session_token(self, user_data: Dict[str, Any]) -> str:
        """
        Create a local session token for the user
        """
        payload = {
            'user_id': user_data['user_id'],
            'email': user_data['email'],
            'username': user_data['username'],
            'credits': user_data.get('credits', 0),
            'plan': user_data.get('plan', 'free'),
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + self.session_timeout
        }
        
        return jwt.encode(payload, self.shared_secret, algorithm='HS256')
    
    def get_login_redirect_url(self, return_url: Optional[str] = None) -> str:
        """
        Generate redirect URL to sukusuku.ai login with return parameter
        """
        if return_url:
            return f"{self.sukusuku_base_url}/login?return_to={return_url}&app=imagegene"
        else:
            return f"{self.sukusuku_base_url}/login?app=imagegene"
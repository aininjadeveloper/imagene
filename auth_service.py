import os
import requests
import logging
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
import jwt

class AuthService:
    def __init__(self):
        self.sukusuku_api_base = "https://c1ba9609-94a3-4895-8d7d-a2f5a0c196c7-00-1q7j60lf4r7la.riker.replit.dev/api"
        self.sukusuku_base_url = "https://c1ba9609-94a3-4895-8d7d-a2f5a0c196c7-00-1q7j60lf4r7la.riker.replit.dev"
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
                        'credits': payload.get('credits', 0),
                        'plan': payload.get('plan', 'free'),
                        'expires_at': payload.get('exp')
                    }
                except jwt.InvalidTokenError:
                    logging.info("Token is not a valid JWT, trying API validation")
            
            # Fallback to API validation
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(
                f"{self.sukusuku_api_base}/auth/validate",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                user_data = response.json()
                return {
                    'valid': True,
                    'user_id': user_data.get('id'),
                    'email': user_data.get('email'),
                    'username': user_data.get('username', user_data.get('name')),
                    'credits': user_data.get('credits', 0),
                    'plan': user_data.get('plan', 'free'),
                    'profile_image': user_data.get('profile_image'),
                    'expires_at': None
                }
            else:
                return {'valid': False, 'error': 'Invalid token'}
                
        except requests.exceptions.RequestException as e:
            logging.error(f"Auth validation failed: {str(e)}")
            return {'valid': False, 'error': 'Authentication service unavailable'}
        except Exception as e:
            logging.error(f"Token validation error: {str(e)}")
            return {'valid': False, 'error': 'Token validation failed'}
    
    def get_user_credits(self, user_id: str, token: str) -> Dict[str, Any]:
        """
        Fetch current user credits from sukusuku.ai
        """
        try:
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(
                f"{self.sukusuku_api_base}/users/{user_id}/credits",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'success': True,
                    'credits': data.get('credits', 0),
                    'plan': data.get('plan', 'free'),
                    'plan_expires': data.get('plan_expires')
                }
            else:
                return {'success': False, 'error': 'Could not fetch credits'}
                
        except requests.exceptions.RequestException as e:
            logging.error(f"Credits fetch failed: {str(e)}")
            return {'success': False, 'error': 'Service unavailable'}
    
    def deduct_credits(self, user_id: str, token: str, amount: int = 1) -> Dict[str, Any]:
        """
        Deduct credits from user account for image generation
        """
        try:
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                'amount': amount,
                'service': 'imagegene',
                'description': 'AI image generation'
            }
            
            response = requests.post(
                f"{self.sukusuku_api_base}/users/{user_id}/credits/deduct",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'success': True,
                    'remaining_credits': data.get('remaining_credits'),
                    'transaction_id': data.get('transaction_id')
                }
            else:
                error_data = response.json() if response.content else {}
                return {
                    'success': False, 
                    'error': error_data.get('error', 'Credit deduction failed')
                }
                
        except requests.exceptions.RequestException as e:
            logging.error(f"Credit deduction failed: {str(e)}")
            return {'success': False, 'error': 'Service unavailable'}
    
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
            return f"{self.sukusuku_base_url}/login?return_to={return_url}"
        else:
            return f"{self.sukusuku_base_url}/login"
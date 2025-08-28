#!/usr/bin/env python3
"""
JWT-based Credit Service for ImageGene
Extracts credits directly from JWT token to ensure user sees the same credits as in Penora
"""

import json
import base64
import logging
from flask import session

logger = logging.getLogger(__name__)

class JWTCreditService:
    """Service to extract credits directly from JWT token"""
    
    def get_user_credits_from_jwt(self, user_id=None):
        """Extract credits from JWT token stored in session"""
        try:
            # Get JWT token from session
            jwt_token = session.get('jwt_token', '')
            if not jwt_token:
                logger.warning("No JWT token found in session")
                return None  # Return None instead of 0 to indicate no JWT token
            
            # Decode JWT token (without verification for credit extraction)
            parts = jwt_token.split('.')
            if len(parts) != 3:
                logger.warning("Invalid JWT token format")
                return None
            
            # Decode the payload (second part)
            payload = parts[1]
            # Add padding if needed
            payload += '=' * (4 - len(payload) % 4)
            
            try:
                decoded_payload = base64.b64decode(payload)
                jwt_data = json.loads(decoded_payload)
                
                # Extract credits from JWT payload
                penora_credits = jwt_data.get('penoraCredits', jwt_data.get('penora_credits', 0))
                imagegene_credits = jwt_data.get('imagegeneCredits', jwt_data.get('imagegene_credits', 0))
                
                # Use imagegene_credits if available, otherwise use penora_credits
                credits = imagegene_credits if imagegene_credits > 0 else penora_credits
                
                logger.info(f"🎫 JWT CREDITS: User has {credits} KU (penora: {penora_credits}, imagegene: {imagegene_credits})")
                return int(credits)
                
            except Exception as e:
                logger.error(f"Error decoding JWT payload: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Error extracting credits from JWT: {e}")
            return None
    
    def get_user_info_from_jwt(self):
        """Extract complete user info from JWT token"""
        try:
            jwt_token = session.get('jwt_token', '')
            if not jwt_token:
                return None
            
            parts = jwt_token.split('.')
            if len(parts) != 3:
                return None
            
            payload = parts[1]
            payload += '=' * (4 - len(payload) % 4)
            
            try:
                decoded_payload = base64.b64decode(payload)
                jwt_data = json.loads(decoded_payload)
                
                return {
                    'user_id': jwt_data.get('userId', ''),
                    'email': jwt_data.get('email', ''),
                    'first_name': jwt_data.get('firstName', ''),
                    'last_name': jwt_data.get('lastName', ''),
                    'profile_image': jwt_data.get('profileImageUrl', ''),
                    'penora_credits': jwt_data.get('penoraCredits', jwt_data.get('penora_credits', 0)),
                    'imagegene_credits': jwt_data.get('imagegeneCredits', jwt_data.get('imagegene_credits', 0)),
                    'app_name': jwt_data.get('appName', 'general')
                }
                
            except Exception as e:
                logger.error(f"Error decoding JWT user info: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Error extracting user info from JWT: {e}")
            return None

    def extract_credits_from_jwt(self):
        """Direct method to extract credits"""
        return self.get_user_credits_from_jwt()
    
    def update_session_credits(self, user_id):
        """Update session credits using JWT token and prevent other systems from overriding"""
        jwt_credits = self.get_user_credits_from_jwt(user_id)
        if jwt_credits is not None:
            # Update session with JWT credits
            if 'user_data' in session:
                session['user_data']['credits'] = jwt_credits
                session.modified = True
                session.permanent = True
                logger.info(f"✅ FRONTEND: Updated session credits to {jwt_credits} for user {user_id}")
                return jwt_credits
        return None

# Global instance
jwt_credit_service = JWTCreditService()
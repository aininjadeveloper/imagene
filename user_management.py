#!/usr/bin/env python3
"""
Streamlined User Management System for ImageGene
Handles user registration, authentication, and KU coins management seamlessly
"""

import logging
import uuid
from datetime import datetime
from typing import Dict, Optional, Any
from flask import session
from models import User
from app import db

logger = logging.getLogger(__name__)

class UserManager:
    """Streamlined user management with seamless KU coins integration"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def create_or_update_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Streamlined user creation/update with automatic KU coins setup
        
        Args:
            user_data: Dictionary containing user information
            
        Returns:
            Dictionary with success status and user details
        """
        try:
            user_id = user_data.get('user_id') or f"user_{uuid.uuid4().hex[:8]}"
            email = user_data.get('email', 'user@sukusuku.ai')
            credits = int(user_data.get('credits', 1000))
            
            # Check if user exists
            user = User.query.filter_by(id=user_id).first()
            
            if not user:
                # Create new user with full KU coins setup
                user = User(
                    id=user_id,
                    email=email,
                    credits=credits,
                    total_purchased=credits,
                    total_used=0,
                    plan_type=user_data.get('plan_type', 'free')
                )
                db.session.add(user)
                self.logger.info(f"✅ NEW USER CREATED: {user_id} with {credits} KU coins")
                action = "created"
            else:
                # Update existing user - preserve existing credits if higher
                user.email = email
                user.credits = max(user.credits, credits)
                user.total_purchased = max(user.total_purchased or 0, credits)
                self.logger.info(f"✅ USER UPDATED: {user_id} now has {user.credits} KU coins")
                action = "updated"
            
            db.session.commit()
            
            return {
                'success': True,
                'action': action,
                'user_id': user_id,
                'credits': user.credits,
                'total_purchased': user.total_purchased,
                'total_used': user.total_used or 0
            }
            
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"❌ USER MANAGEMENT ERROR: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def setup_user_session(self, user_data: Dict[str, Any]) -> bool:
        """
        Setup comprehensive user session with KU coins data
        
        Args:
            user_data: User information dictionary
            
        Returns:
            Boolean indicating success
        """
        try:
            user_id = user_data.get('user_id')
            if not user_id:
                return False
            
            # Get user from database for accurate data
            user = User.query.filter_by(id=user_id).first()
            if not user:
                return False
            
            # Setup comprehensive session with proper Flask session handling
            from flask import session
            session["user_data"] = {
                "valid": True,
                "user_id": user_id,
                "username": user_data.get('username') or user_data.get('first_name') or 'User',
                "email": user.email,
                "credits": user.credits,
                "plan": user_data.get('plan') or 'free',
                "first_name": user_data.get('first_name') or 'User',
                "last_name": user_data.get('last_name') or '',
                "profile_image": user_data.get('profile_image'),
                "expires_at": user_data.get('expires_at'),
                "total_purchased": user.total_purchased or 0,
                "total_used": user.total_used or 0,
                "last_updated": datetime.now().isoformat()
            }
            session.permanent = True
            
            self.logger.info(f"✅ SESSION SETUP: User {user_id} authenticated with {user.credits} KU coins")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ SESSION SETUP ERROR: {e}")
            return False
    
    def get_user_credits(self, user_id: str) -> int:
        """Get current KU coins balance for user - REDIRECTED TO JWT SYSTEM"""
        try:
            # ALWAYS use JWT system instead of database
            from jwt_credit_service import jwt_credit_service
            jwt_credits = jwt_credit_service.extract_credits_from_jwt()
            
            if jwt_credits is not None:
                self.logger.info(f"🎫 JWT REDIRECT: Using JWT credits ({jwt_credits} KU) for user {user_id}")
                return jwt_credits
            else:
                self.logger.warning(f"⚠️ NO JWT TOKEN: No credits available for user {user_id}")
                return 0
                
        except Exception as e:
            self.logger.error(f"Error getting JWT credits: {e}")
            return 0
    
    def deduct_credits(self, user_id: str, amount: int, description: str = "KU coins usage") -> Dict[str, Any]:
        """
        Deduct KU coins from user account with full tracking
        
        Args:
            user_id: User identifier
            amount: Number of KU coins to deduct
            description: Description of the transaction
            
        Returns:
            Dictionary with transaction result
        """
        try:
            user = User.query.filter_by(id=user_id).first()
            if not user:
                return {'success': False, 'error': 'User not found'}
            
            if user.credits < amount:
                return {'success': False, 'error': 'Insufficient KU coins'}
            
            # Deduct credits and update usage tracking
            user.credits -= amount
            user.total_used = (user.total_used or 0) + amount
            db.session.commit()
            
            # Update session
            if session.get('user_data', {}).get('user_id') == user_id:
                session['user_data']['credits'] = user.credits
                session['user_data']['total_used'] = user.total_used
                session.permanent = True
            
            self.logger.info(f"✅ DEDUCTED: {amount} KU coins from {user_id}, balance: {user.credits}")
            
            return {
                'success': True,
                'amount_deducted': amount,
                'new_balance': user.credits,
                'description': description
            }
            
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"❌ CREDIT DEDUCTION ERROR: {e}")
            return {'success': False, 'error': str(e)}
    
    def refresh_user_data(self, user_id: str) -> Dict[str, Any]:
        """Refresh user data from database and update session"""
        try:
            user = User.query.filter_by(id=user_id).first()
            if not user:
                return {'success': False, 'error': 'User not found'}
            
            # Update session with fresh data
            if session.get('user_data', {}).get('user_id') == user_id:
                session['user_data'].update({
                    'credits': user.credits,
                    'total_purchased': user.total_purchased or 0,
                    'total_used': user.total_used or 0,
                    'last_updated': datetime.now().isoformat()
                })
                session.permanent = True
            
            return {
                'success': True,
                'credits': user.credits,
                'total_purchased': user.total_purchased or 0,
                'total_used': user.total_used or 0
            }
            
        except Exception as e:
            self.logger.error(f"Error refreshing user data: {e}")
            return {'success': False, 'error': str(e)}

# Global instance
user_manager = UserManager()
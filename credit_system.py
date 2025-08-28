"""
Unified KU Credit System for ImageGene
Synchronized with Penora API for cross-app credit sharing
"""

import requests
import logging
import os
from functools import wraps
from flask import session, jsonify, request
import time

# Penora API configuration - Production endpoints
PENORA_API_BASE = "https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev/api"
PENORA_API_FALLBACK = "https://penora.com/api"  # Alternative endpoint

class KUCreditSystem:
    def __init__(self):
        self.session_timeout = 3600  # 1 hour
        self.cache = {}  # Simple cache for credits
        self.cache_timeout = 30  # Cache for 30 seconds
        
    def get_user_credits(self, user_id):
        """Get current credit balance from Penora unified system with caching"""
        # Check cache first
        cache_key = f"credits_{user_id}"
        current_time = time.time()
        
        if cache_key in self.cache:
            cached_data, cached_time = self.cache[cache_key]
            if current_time - cached_time < self.cache_timeout:
                logging.info(f"💾 CACHE HIT: User {user_id} credits: {cached_data}")
                return cached_data
        
        # Cache miss or expired, fetch from Penora API using JWT token data
        # Extract JWT token from session to get real user info  
        from flask import session
        jwt_token = session.get('jwt_token', '')
        
        endpoints = [
            f"{PENORA_API_BASE}/user-credits?user_id={user_id}&jwt_token={jwt_token}",
            f"{PENORA_API_BASE}/credits?user_id={user_id}&jwt_token={jwt_token}", 
            f"{PENORA_API_BASE}/token-credits?jwt_token={jwt_token}",
            f"{PENORA_API_BASE}/user/{user_id}/credits"
        ]
        
        headers = {
            'User-Agent': 'ImageGene-App/1.0',
            'Accept': 'application/json',
            'X-App-Source': 'imagegene',
            'Content-Type': 'application/json',
            'X-API-Key': os.getenv("PENORA_API_KEY", "")
        }
        
        for endpoint in endpoints:
            try:
                logging.info(f"🔍 TRYING: {endpoint}")
                response = requests.get(endpoint, headers=headers, timeout=3)
                
                if response.status_code == 200:
                    data = response.json()
                    credits = data.get('credits', data.get('ku_balance', data.get('balance', data.get('remainingKu', data.get('penora_credits', data.get('imagegene_credits'))))))
                    if credits is not None:
                        # Cache the result
                        self.cache[cache_key] = (credits, current_time)
                        logging.info(f"✅ PENORA SUCCESS: User {user_id} has {credits} KU from {endpoint}")
                        return int(credits)
                    else:
                        logging.warning(f"⚠️ NO CREDITS FIELD: {endpoint} returned data without credits field: {data}")
                        
                logging.warning(f"❌ ENDPOINT FAILED: {endpoint} returned {response.status_code}")
                        
            except Exception as e:
                logging.warning(f"❌ ENDPOINT ERROR: {endpoint} - {e}")
                continue
        
        # If all Penora endpoints fail, return 0 credits (no free credits)
        logging.error(f"🚨 ALL PENORA ENDPOINTS FAILED for user {user_id}. No credits available.")
        return 0
    
    def deduct_credits(self, user_id, amount, operation):
        """Deduct credits from Penora API"""
        try:
            headers = {
                'User-Agent': 'ImageGene-App/1.0',
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'X-App-Source': 'imagegene',
                'X-API-Key': os.getenv("PENORA_API_KEY", "")
            }
            
            response = requests.post(
                f"{PENORA_API_BASE}/deduct-credits",
                json={
                    "user_id": user_id,
                    "amount": amount,
                    "description": operation,
                    "app_source": "imagegene"
                },
                headers=headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    # Clear cache after successful deduction
                    cache_key = f"credits_{user_id}"
                    if cache_key in self.cache:
                        del self.cache[cache_key]
                    
                    return {
                        "success": True,
                        "remaining_credits": data.get('remaining_credits', 0),
                        "deducted": amount
                    }
            
            logging.warning(f"Penora credit deduction failed: {response.status_code}")
            return {"success": False, "error": "Penora API deduction failed"}
                
        except Exception as e:
            logging.error(f"Penora credit deduction error: {e}")
            # Try local deduction as fallback
            return self.deduct_local_credits(user_id, amount, operation)
    
    def check_sufficient_credits(self, user_id, required_amount):
        """Check if user has sufficient credits"""
        current_credits = self.get_user_credits(user_id)
        return {
            "sufficient": current_credits >= required_amount,
            "current_credits": current_credits,
            "required": required_amount
        }
    
    def sync_session_credits(self, user_id):
        """Sync credits between Penora and local session - DEPRECATED: JWT system is now primary"""
        try:
            # Check if JWT credit system is active (do not override JWT credits)
            from jwt_credit_service import jwt_credit_service
            jwt_credits = jwt_credit_service.extract_credits_from_jwt()
            
            if jwt_credits is not None:
                # JWT system is active, use those credits instead
                logging.info(f"🎫 JWT ACTIVE: Using JWT credits ({jwt_credits} KU) instead of credit_system for user {user_id}")
                return jwt_credits
                
            # Fallback to old system only if no JWT available
            current_credits = self.get_user_credits(user_id)
            
            # Update session with latest credits
            if 'user_data' in session:
                session['user_data']['credits'] = current_credits
                session.modified = True
                
            logging.info(f"✅ SYNC: User {user_id} credits updated to {current_credits} KU")
            return current_credits
            
        except Exception as e:
            logging.error(f"Credit sync failed: {e}")
            # Fallback to local credits
            local_credits = self.get_local_credits(user_id)
            if 'user_data' in session:
                session['user_data']['credits'] = local_credits
                session.modified = True
            return local_credits

    def get_local_credits(self, user_id):
        """Get credits from local database as fallback"""
        try:
            from models import User, db
            user = User.query.filter_by(id=user_id).first()
            if user and hasattr(user, 'credits'):
                logging.info(f"💾 LOCAL CREDITS: User {user_id} has {user.credits} KU")
                return user.credits
            else:
                # No credits found for user
                logging.info(f"❌ NO CREDITS: User {user_id} has no credits in local system")
                return 0
        except Exception as e:
            logging.error(f"Error getting local credits: {e}")
            return 0  # No fallback credits
    
    def deduct_local_credits(self, user_id, amount, operation):
        """Deduct credits from local database"""
        try:
            from models import User, db
            user = User.query.filter_by(id=user_id).first()
            if user:
                if not hasattr(user, 'credits') or user.credits is None:
                    user.credits = 1000  # Initialize if missing
                
                if user.credits >= amount:
                    user.credits -= amount
                    db.session.commit()
                    
                    # Clear cache
                    cache_key = f"credits_{user_id}"
                    if cache_key in self.cache:
                        del self.cache[cache_key]
                    
                    logging.info(f"💰 LOCAL DEDUCT: {amount} KU from user {user_id}, remaining: {user.credits}")
                    return {
                        "success": True,
                        "remaining_credits": user.credits,
                        "deducted": amount
                    }
                else:
                    return {"success": False, "error": "Insufficient credits"}
            else:
                return {"success": False, "error": "User not found"}
        except Exception as e:
            logging.error(f"Error deducting local credits: {e}")
            return {"success": False, "error": str(e)}

# Global credit system instance
credit_system = KUCreditSystem()

def require_credits(amount, operation):
    """Decorator to ensure sufficient credits before operation"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_data = session.get('user_data')
            if not user_data or not user_data.get('user_id'):
                return jsonify({"error": "Authentication required"}), 401
            
            user_id = user_data['user_id']
            
            # Check credits
            credit_check = credit_system.check_sufficient_credits(user_id, amount)
            if not credit_check['sufficient']:
                return jsonify({
                    "error": f"Insufficient credits. Need {amount} KU, have {credit_check['current_credits']} KU",
                    "required": amount,
                    "current": credit_check['current_credits']
                }), 402
            
            # Deduct credits
            deduction = credit_system.deduct_credits(user_id, amount, operation)
            if not deduction['success']:
                return jsonify({"error": "Credit deduction failed"}), 500
            
            # Sync session
            credit_system.sync_session_credits(user_id)
            
            # Continue with original function
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def get_credit_status(user_id):
    """Get comprehensive credit status"""
    return {
        "credits": credit_system.get_user_credits(user_id),
        "display": f"{credit_system.get_user_credits(user_id)} KU",
        "synchronized": True,
        "app": "imagegene"
    }
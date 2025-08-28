"""
Unified KU Credit System for ImageGene
Synchronized with Penora API for cross-app credit sharing
"""

import logging
from functools import wraps
from flask import session, jsonify, request
from unified_service import UnifiedService
import time

class KUCreditSystem:
    def __init__(self):
        self.session_timeout = 3600  # 1 hour
        self.cache = {}  # Simple cache for credits
        self.cache_timeout = 30  # Cache for 30 seconds
        self.unified_service = UnifiedService()
        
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
        
        # Cache miss or expired, fetch from unified API
        try:
            credits = self.unified_service.get_user_credits(user_id)
            if credits >= 0:  # Valid credits response
                # Cache the result
                self.cache[cache_key] = (credits, current_time)
                logging.info(f"✅ UNIFIED API: User {user_id} has {credits} KU credits")
                return int(credits)
        except Exception as e:
            logging.error(f"❌ Error getting credits via unified service: {e}")
        
        logging.error(f"🚨 FAILED to get credits for user {user_id}")
        return 0
    
    def deduct_credits(self, user_id, amount, operation):
        """Deduct credits using unified service"""
        try:
            result = self.unified_service.deduct_credits(user_id, amount, operation)
            if result.get('success'):
                # Clear cache after successful deduction
                cache_key = f"credits_{user_id}"
                if cache_key in self.cache:
                    del self.cache[cache_key]
                
                return {
                    "success": True,
                    "remaining_credits": result.get('new_balance', 0),
                    "deducted": amount
                }
            else:
                logging.warning(f"Credit deduction failed: {result.get('error', 'Unknown error')}")
                return {"success": False, "error": result.get('error', 'Deduction failed')}
                
        except Exception as e:
            logging.error(f"Unified service credit deduction error: {e}")
            return {"success": False, "error": str(e)}
    
    def check_sufficient_credits(self, user_id, required_amount):
        """Check if user has sufficient credits"""
        current_credits = self.get_user_credits(user_id)
        return {
            "sufficient": current_credits >= required_amount,
            "current_credits": current_credits,
            "required": required_amount
        }
    
    def sync_session_credits(self, user_id):
        """Sync credits between Penora and local session"""
        try:
            current_credits = self.get_user_credits(user_id)
            
            # Update session with latest credits
            if 'user_data' in session:
                session['user_data']['credits'] = current_credits
                session.modified = True
                
            logging.info(f"✅ SYNC: User {user_id} credits updated to {current_credits} KU")
            return current_credits
            
        except Exception as e:
            logging.error(f"Credit sync failed: {e}")
            # Fallback to default
            if 'user_data' in session:
                session['user_data']['credits'] = DEFAULT_CREDITS
                session.modified = True
            return DEFAULT_CREDITS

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
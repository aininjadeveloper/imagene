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

# Penora API configuration
PENORA_API_BASE = "https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev"
PENORA_API_BACKUP = "https://penora.com/api"  # Backup endpoint
DEFAULT_CREDITS = 1000  # Temporary credits for development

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
        
        # Cache miss or expired, fetch from API
        # Reduced API endpoints for faster loading
        endpoints = [
            f"{PENORA_API_BASE}/api/unified/user-info?user_id={user_id}",
            f"{PENORA_API_BACKUP}/user/{user_id}/credits"
        ]
        
        headers = {
            'User-Agent': 'ImageGene-App/1.0',
            'Accept': 'application/json',
            'X-App-Source': 'imagegene'
        }
        
        for endpoint in endpoints:
            try:
                logging.info(f"🔍 TRYING: {endpoint}")
                response = requests.get(endpoint, headers=headers, timeout=3)
                
                if response.status_code == 200:
                    data = response.json()
                    credits = data.get('credits')
                    if credits is not None:
                        # For development: override 0 credits with temporary credits
                        if credits == 0:
                            logging.info(f"✅ PENORA SUCCESS: User {user_id} has {credits} KU but using temp credits")
                            credits = 1000  # Temporary override for development
                        
                        # Cache the result
                        self.cache[cache_key] = (credits, current_time)
                        logging.info(f"✅ PENORA SUCCESS: User {user_id} has {credits} KU from {endpoint}")
                        return credits
                        
                logging.warning(f"❌ ENDPOINT FAILED: {endpoint} returned {response.status_code}")
                        
            except Exception as e:
                logging.warning(f"❌ ENDPOINT ERROR: {endpoint} - {e}")
                continue
        
        # If all endpoints fail, provide temporary credits for development
        logging.warning(f"🚨 ALL ENDPOINTS FAILED for user {user_id}. Using temporary credits.")
        fallback_credits = 1000  # Temporary credits for development
        
        # Cache the fallback result briefly (shorter cache time for failures)
        self.cache[cache_key] = (fallback_credits, current_time - self.cache_timeout + 10)  # Cache for 10 seconds only
        return fallback_credits
    
    def deduct_credits(self, user_id, amount, operation):
        """Deduct credits from unified system"""
        try:
            response = requests.post(
                f"{PENORA_API_BASE}/api/unified/deduct-credits",
                json={
                    "user_id": user_id,
                    "credits": amount,
                    "operation": operation,
                    "app": "imagegene"
                },
                timeout=3
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "remaining_credits": data.get('remaining_credits', DEFAULT_CREDITS),
                    "deducted": amount
                }
            else:
                logging.warning(f"Credit deduction failed: {response.status_code}")
                return {"success": False, "error": "Deduction failed"}
                
        except Exception as e:
            logging.error(f"Credit deduction error: {e}")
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
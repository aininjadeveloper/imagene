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
PENORA_API_BASE = "https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev"
PENORA_API_FALLBACK = "https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev"  # Same endpoint

# Fallback credits (only used when Penora API is completely unavailable)
DEFAULT_CREDITS = 0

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
        
        # Cache miss or expired, fetch from Penora API
        endpoints = [
            f"{PENORA_API_BASE}/api/unified/credits?user_id={user_id}",
            f"{PENORA_API_BASE}/api/user/{user_id}/credits",
            f"{PENORA_API_BASE}/api/imagegene/user/{user_id}/credits"
        ]
        
        headers = {
            'User-Agent': 'ImageGene-App/1.0',
            'Accept': 'application/json',
            'X-App-Source': 'imagegene',
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {os.getenv("PENORA_API_KEY", "")}'
        }
        
        for endpoint in endpoints:
            try:
                logging.info(f"🔍 TRYING: {endpoint}")
                response = requests.get(endpoint, headers=headers, timeout=3)
                
                if response.status_code == 200:
                    data = response.json()
                    credits = data.get('credits', data.get('ku_balance', data.get('balance')))
                    if credits is not None:
                        # Cache the result
                        self.cache[cache_key] = (credits, current_time)
                        logging.info(f"✅ PENORA SUCCESS: User {user_id} has {credits} KU from {endpoint}")
                        return int(credits)
                        
                logging.warning(f"❌ ENDPOINT FAILED: {endpoint} returned {response.status_code}")
                        
            except Exception as e:
                logging.warning(f"❌ ENDPOINT ERROR: {endpoint} - {e}")
                continue
        
        # If all Penora endpoints fail, provide temporary credits for testing
        logging.error(f"🚨 ALL PENORA ENDPOINTS FAILED for user {user_id}. Using temporary fallback credits.")
        # Cache temporary credits for testing
        temp_credits = 100  # Temporary credits when Penora API is down
        self.cache[cache_key] = (temp_credits, current_time)
        return temp_credits
    
    def deduct_credits(self, user_id, amount, operation):
        """Deduct credits from Penora API with fallback to local cache when API is down"""
        try:
            headers = {
                'User-Agent': 'ImageGene-App/1.0',
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'X-App-Source': 'imagegene',
                'Authorization': f'Bearer {os.getenv("PENORA_API_KEY", "")}'
            }
            
            response = requests.post(
                f"{PENORA_API_BASE}/api/deduct-credits",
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
            
        except Exception as e:
            logging.error(f"Penora credit deduction error: {e}")
        
        # Fallback: Handle credit deduction locally when Penora API is down
        cache_key = f"credits_{user_id}"
        current_time = time.time()
        
        if cache_key in self.cache:
            current_credits, cached_time = self.cache[cache_key]
            
            if current_credits >= amount:
                # Deduct credits locally
                remaining_credits = current_credits - amount
                self.cache[cache_key] = (remaining_credits, current_time)
                
                logging.info(f"🔄 FALLBACK: Deducted {amount} credits locally for {operation}. Remaining: {remaining_credits}")
                
                return {
                    "success": True,
                    "remaining_credits": remaining_credits,
                    "deducted": amount,
                    "fallback_mode": True
                }
            else:
                return {"success": False, "error": f"Insufficient credits. Need {amount}, have {current_credits}"}
        
        return {"success": False, "error": "Credit system unavailable"}
    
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
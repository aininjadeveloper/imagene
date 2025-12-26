"""
Unified KU Credit System for ImageGene
Uses LOCAL DATABASE as primary source - no external API dependency
"""

import logging
from functools import wraps
from flask import session, jsonify, request
import time

# Default credits for new users
DEFAULT_CREDITS = 50

class KUCreditSystem:
    def __init__(self):
        self.session_timeout = 3600  # 1 hour
        self.cache = {}  # Simple cache for credits
        self.cache_timeout = 30  # Cache for 30 seconds
        
    def get_user_credits(self, user_id):
        """Get current credit balance from LOCAL DATABASE"""
        # First check session cache
        if 'user_data' in session and session['user_data'].get('credits') is not None:
            session_credits = session['user_data'].get('credits', 0)
            if session_credits > 0:
                logging.info(f"💾 SESSION: User {user_id} credits: {session_credits}")
                return int(session_credits)
        
        # Try local database
        try:
            from models import User
            user = User.query.filter_by(id=user_id).first()
            if user:
                credits = user.credits if user.credits is not None else DEFAULT_CREDITS
                logging.info(f"✅ DATABASE: User {user_id} has {credits} KU credits")
                # Update session to stay in sync
                if 'user_data' in session:
                    session['user_data']['credits'] = credits
                    session.modified = True
                return int(credits)
            else:
                # User not in database, check session
                if 'user_data' in session:
                    return int(session['user_data'].get('credits', DEFAULT_CREDITS))
        except Exception as e:
            logging.error(f"❌ Database error getting credits: {e}")
        
        # Fallback to session credits
        if 'user_data' in session:
            return int(session['user_data'].get('credits', DEFAULT_CREDITS))
        
        return DEFAULT_CREDITS
    
    def deduct_credits(self, user_id, amount, operation):
        """Deduct credits from LOCAL DATABASE and session"""
        try:
            from models import User, CreditTransaction
            from app import db
            
            # Get current credits
            current_credits = self.get_user_credits(user_id)
            
            if current_credits < amount:
                return {
                    "success": False, 
                    "error": f"Insufficient credits. Need {amount} KU, have {current_credits} KU"
                }
            
            new_balance = current_credits - amount
            
            # Update database
            user = User.query.filter_by(id=user_id).first()
            if user:
                user.credits = new_balance
                user.total_used = (user.total_used or 0) + amount
                
                # Log transaction
                transaction = CreditTransaction(
                    user_id=user_id,
                    type='Used',
                    description=operation,
                    credits_changed=-amount,
                    credits_after=new_balance
                )
                db.session.add(transaction)
                db.session.commit()
                logging.info(f"✅ DEDUCTED {amount} KU from {user_id}: {operation} (New balance: {new_balance})")
            
            # Update session
            if 'user_data' in session:
                session['user_data']['credits'] = new_balance
                session.modified = True
            
            return {
                "success": True,
                "remaining_credits": new_balance,
                "deducted": amount
            }
                
        except Exception as e:
            logging.error(f"Credit deduction error: {e}")
            import traceback
            traceback.print_exc()
            return {"success": False, "error": str(e)}
    
    def add_credits(self, user_id, amount, description="Credit addition"):
        """Add credits to user account"""
        try:
            from models import User, CreditTransaction
            from app import db
            
            current_credits = self.get_user_credits(user_id)
            new_balance = current_credits + amount
            
            # Update database
            user = User.query.filter_by(id=user_id).first()
            if user:
                user.credits = new_balance
                user.total_purchased = (user.total_purchased or 0) + amount
                
                # Log transaction
                transaction = CreditTransaction(
                    user_id=user_id,
                    type='Addition',
                    description=description,
                    credits_changed=amount,
                    credits_after=new_balance
                )
                db.session.add(transaction)
                db.session.commit()
                logging.info(f"✅ ADDED {amount} KU to {user_id}: {description} (New balance: {new_balance})")
            
            # Update session
            if 'user_data' in session:
                session['user_data']['credits'] = new_balance
                session.modified = True
            
            return {
                "success": True,
                "new_balance": new_balance,
                "added": amount
            }
                
        except Exception as e:
            logging.error(f"Credit addition error: {e}")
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
        """Sync credits between database and session - DATABASE is source of truth"""
        try:
            from models import User
            
            user = User.query.filter_by(id=user_id).first()
            if user:
                credits = user.credits if user.credits is not None else DEFAULT_CREDITS
            else:
                # No user in DB, use session credits
                credits = session.get('user_data', {}).get('credits', DEFAULT_CREDITS)
            
            # Update session with database credits
            if 'user_data' in session:
                session['user_data']['credits'] = credits
                session.modified = True
                
            logging.info(f"✅ SYNC: User {user_id} credits synced to {credits} KU")
            return credits
            
        except Exception as e:
            logging.error(f"Credit sync failed: {e}")
            # Fallback to session
            if 'user_data' in session:
                return session['user_data'].get('credits', DEFAULT_CREDITS)
            return DEFAULT_CREDITS
    
    def ensure_user_in_database(self, user_id, username, email, credits=None):
        """Ensure user exists in local database with credits"""
        try:
            from models import User
            from app import db
            
            user = User.query.filter_by(id=user_id).first()
            if not user:
                # Create new user
                user = User(
                    id=user_id,
                    email=email,
                    first_name=username.split()[0] if username else 'User',
                    last_name=username.split()[-1] if len(username.split()) > 1 else '',
                    credits=credits if credits is not None else DEFAULT_CREDITS,
                    original_credits=credits if credits is not None else DEFAULT_CREDITS,
                    plan_type='free'
                )
                db.session.add(user)
                db.session.commit()
                logging.info(f"✅ Created user {user_id} in database with {user.credits} KU credits")
            elif credits is not None and user.credits != credits:
                # Update credits if explicitly provided
                user.credits = credits
                db.session.commit()
                logging.info(f"✅ Updated user {user_id} credits to {credits} KU in database")
            
            return user.credits
            
        except Exception as e:
            logging.error(f"Error ensuring user in database: {e}")
            import traceback
            traceback.print_exc()
            return credits if credits is not None else DEFAULT_CREDITS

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
            
            # Continue with original function
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def get_credit_status(user_id):
    """Get comprehensive credit status"""
    credits = credit_system.get_user_credits(user_id)
    return {
        "credits": credits,
        "display": f"{credits} KU",
        "synchronized": True,
        "app": "imagegene"
    }
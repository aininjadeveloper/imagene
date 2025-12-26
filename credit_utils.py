"""
Credit management utilities for ImageGene Studio
"""
import logging
from flask import session

def check_and_deduct_credits(user_data, credits_needed):
    """
    Check if user has sufficient credits and deduct them
    Returns tuple: (success: bool, remaining_credits: int, error_message: str)
    """
    try:
        from models import User
        from app import db
        
        current_credits = user_data.get('credits', 0)
        
        # Check if user has sufficient credits
        if current_credits < credits_needed:
            return False, current_credits, f"Insufficient credits. Need {credits_needed} KU coins, have {current_credits}."
        
        # Deduct credits from session
        new_balance = current_credits - credits_needed
        session['user_data']['credits'] = new_balance
        
        # Update database
        user_id = user_data.get('user_id')
        if user_id:
            user = User.query.filter_by(id=user_id).first()
            if user:
                user.credits = max(0, user.credits - credits_needed)
                db.session.commit()
                logging.info(f"✅ CREDIT DEDUCTION: User {user_id} used {credits_needed} KU, now has {user.credits} KU coins")
                return True, user.credits, None
        
        return True, new_balance, None
        
    except Exception as e:
        logging.error(f"Error in credit deduction: {e}")
        return False, user_data.get('credits', 0), f"Credit system error: {str(e)}"

def get_tool_credit_costs():
    """Get the credit costs for each tool"""
    return {
        'generate': 3,      # Text to image generation
        'img2img': 2,       # Image to image transformation  
        'remove_bg': 1,     # Background removal
        'upscale': 2,       # AI upscaling
        'face_restore': 1,  # Face enhancement
        'inpaint': 2,       # Inpainting
        'outpaint': 2,      # Outpainting
        'unblur': 2         # Unblur/deblur
    }

def refresh_user_credits(user_data):
    """Refresh credits from database and update session"""
    try:
        from models import User
        
        user_id = user_data.get('user_id')
        if user_id:
            user = User.query.filter_by(id=user_id).first()
            if user:
                session['user_data']['credits'] = user.credits
                session.permanent = True
                logging.info(f"✅ REFRESHED: User {user_id} credits updated to {user.credits} KU coins")
                return user.credits
        return user_data.get('credits', 0)
    except Exception as e:
        logging.error(f"Error refreshing credits: {e}")
        return user_data.get('credits', 0)
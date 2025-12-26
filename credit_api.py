"""
Credit API endpoints for ImageGene Studio
Implements the exact specification for credit checking and deduction
"""
import logging
from flask import Blueprint, request, jsonify, session
from credit_utils import check_and_deduct_credits, get_tool_credit_costs, refresh_user_credits
from models import User
from app import db
import uuid

credit_api = Blueprint('credit_api', __name__)

@credit_api.route('/api/credits/check', methods=['POST'])
def check_credits():
    """
    Check if user can run a tool
    Input: { userId, tool: "text2img" | "img2img" | "remove_bg" | "upscale" | "convert" }
    Output: { canRun: boolean, balance: number, required: number }
    """
    try:
        data = request.get_json()
        user_id = data.get('userId')
        tool = data.get('tool')
        
        if not user_id or not tool:
            return jsonify({'error': 'userId and tool are required'}), 400
        
        # Get current user data
        user_data = session.get('user_data', {})
        if user_data.get('user_id') != user_id:
            return jsonify({'error': 'Invalid user session'}), 401
        
        # Get credit costs
        credit_costs = get_tool_credit_costs()
        required = credit_costs.get(tool, 0)
        
        # Get current balance
        current_balance = refresh_user_credits(user_data)
        
        can_run = current_balance >= required
        
        return jsonify({
            'canRun': can_run,
            'balance': current_balance,
            'required': required
        })
        
    except Exception as e:
        logging.error(f"Error in credits check: {e}")
        return jsonify({'error': 'Credit check failed'}), 500

@credit_api.route('/api/credits/deduct', methods=['POST'])
def deduct_credits():
    """
    Deduct credits for a tool usage
    Input: { userId, tool, cost, opId? }
    Output: { ok: boolean, newBalance: number }
    """
    try:
        data = request.get_json()
        user_id = data.get('userId')
        tool = data.get('tool')
        cost = data.get('cost')
        op_id = data.get('opId')  # For idempotency
        
        if not user_id or not tool or cost is None:
            return jsonify({'error': 'userId, tool, and cost are required'}), 400
        
        # Get current user data
        user_data = session.get('user_data', {})
        if user_data.get('user_id') != user_id:
            return jsonify({'error': 'Invalid user session'}), 401
        
        # Validate cost matches expected
        credit_costs = get_tool_credit_costs()
        expected_cost = credit_costs.get(tool, 0)
        if cost != expected_cost:
            return jsonify({'error': f'Invalid cost. Expected {expected_cost}, got {cost}'}), 400
        
        # Deduct credits
        success, remaining_credits, error_msg = check_and_deduct_credits(user_data, cost)
        
        if not success:
            return jsonify({'ok': False, 'error': error_msg}), 402
        
        return jsonify({
            'ok': True,
            'newBalance': remaining_credits
        })
        
    except Exception as e:
        logging.error(f"Error in credits deduction: {e}")
        return jsonify({'ok': False, 'error': 'Credit deduction failed'}), 500

def get_tool_credit_costs():
    """Get the credit costs for each tool matching the spec"""
    return {
        'text2img': 3,      # Text to image generation
        'img2img': 2,       # Image to image transformation  
        'remove_bg': 1,     # Background removal
        'upscale': 2,       # AI upscaling
        'face_restore': 1,  # Face enhancement
        'inpaint': 2,       # Inpainting
        'outpaint': 2,      # Outpainting
        'unblur': 2,        # Unblur/deblur
        'convert': 0        # Format conversion (free)
    }
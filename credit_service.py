"""
Credit System Service - Based on Penora's credit architecture
Handles credit management, transactions, and payment processing
"""

import logging
import os
import requests
import razorpay
import hashlib
import hmac
from datetime import datetime
from sqlalchemy import text

class CreditService:
    def __init__(self):
        self.razorpay_key_id = os.environ.get('RAZORPAY_KEY_ID')
        self.razorpay_key_secret = os.environ.get('RAZORPAY_KEY_SECRET')
        
        # Initialize Razorpay client
        if self.razorpay_key_id and self.razorpay_key_secret:
            self.razorpay_client = razorpay.Client(auth=(self.razorpay_key_id, self.razorpay_key_secret))
        else:
            self.razorpay_client = None
            logging.warning("Razorpay credentials not found")
        
    def get_user_credits(self, user_id):
        """Get current user credit balance with enhanced Penora-style analytics"""
        try:
            from app import db
            from models import User
            
            user = User.query.filter_by(id=user_id).first()
            if user:
                return {
                    'success': True,
                    'credits': user.credits,
                    'original_credits': user.original_credits or 0,
                    'used_credits': user.total_used or 0,
                    'total_purchased': user.total_purchased or 0,
                    'plan_type': user.plan_type or 'free',
                    'subscription_id': user.subscription_id,
                    'plan_expires_at': user.plan_expires_at.isoformat() if user.plan_expires_at else None,
                    'usage_stats': {
                        'lifetime_purchased': user.total_purchased or 0,
                        'lifetime_used': user.total_used or 0,
                        'current_balance': user.credits,
                        'efficiency_ratio': round((user.total_used or 0) / max(user.total_purchased or 1, 1) * 100, 1)
                    }
                }
            return {'success': False, 'error': 'User not found'}
        except Exception as e:
            logging.error(f"Error getting user credits: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def deduct_credits(self, user_id, amount, description, metadata=None):
        """Deduct KU coins from user account and log transaction with enhanced tracking"""
        try:
            from app import db
            from models import User, CreditTransaction
            from flask import request
            
            user = User.query.filter_by(id=user_id).first()
            if not user:
                return {'success': False, 'error': 'User not found'}
            
            if user.credits < amount:
                return {'success': False, 'error': 'Insufficient KU coins'}
            
            # Deduct KU coins with enhanced tracking
            user.credits -= amount
            user.total_used = (user.total_used or 0) + amount
            
            # Enhanced transaction logging with Penora-style metadata
            transaction = CreditTransaction(
                user_id=user_id,
                type='Used',
                description=description,
                credits_changed=-amount,
                credits_after=user.credits,
                timestamp=datetime.utcnow(),
                ip_address=request.remote_addr if request else None,
                user_agent=request.headers.get('User-Agent', '')[:255] if request else None,
                api_source='imagegene'
            )
            
            db.session.add(transaction)
            db.session.commit()
            
            return {
                'success': True,
                'remaining_credits': user.credits,
                'transaction_id': transaction.id,
                'new_balance': user.credits,
                'total_used': user.total_used
            }
            
        except Exception as e:
            from app import db
            db.session.rollback()
            logging.error(f"Error deducting credits: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def add_credits(self, user_id, amount, description, transaction_type='Addition'):
        """Add credits to user account and log transaction"""
        try:
            from app import db
            from models import User, CreditTransaction
            
            user = User.query.filter_by(id=user_id).first()
            if not user:
                return {'success': False, 'error': 'User not found'}
            
            # Add credits
            user.credits += amount
            if not user.original_credits:
                user.original_credits = amount
            else:
                user.original_credits += amount
            
            # Log transaction
            transaction = CreditTransaction(
                user_id=user_id,
                type=transaction_type,
                description=description,
                credits_changed=amount,
                credits_after=user.credits,
                timestamp=datetime.utcnow()
            )
            
            db.session.add(transaction)
            db.session.commit()
            
            return {
                'success': True,
                'new_balance': user.credits,
                'transaction_id': transaction.id
            }
            
        except Exception as e:
            from app import db
            db.session.rollback()
            logging.error(f"Error adding credits: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_transaction_history(self, user_id, limit=20):
        """Get user transaction history"""
        try:
            from models import CreditTransaction
            
            transactions = CreditTransaction.query.filter_by(user_id=user_id)\
                .order_by(CreditTransaction.timestamp.desc())\
                .limit(limit).all()
            
            return {
                'success': True,
                'transactions': [{
                    'id': t.id,
                    'date': t.timestamp.strftime('%Y-%m-%d'),
                    'time': t.timestamp.strftime('%H:%M:%S'),
                    'type': t.type,
                    'description': t.description,
                    'credits': t.credits_changed,
                    'credits_after': t.credits_after,
                    'price': t.price
                } for t in transactions]
            }
            
        except Exception as e:
            logging.error(f"Error getting transaction history: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_credit_packages(self):
        """Get available Ku coin packages matching Penora's exact pricing structure"""
        return {
            'monthly': [
                {
                    'id': 'lite_monthly',
                    'name': 'Lite',
                    'credits': 500,
                    'price': 20.00,
                    'currency': '$',
                    'per_credit': 0.04,
                    'description': 'Perfect for new writers & casual users',
                    'popular': False,
                    'billing': 'monthly',
                    'features': ['~250,000 words/month', '~250 images/month', '1 MB Storage', 'Standard Support']
                },
                {
                    'id': 'pro_monthly',
                    'name': 'Pro',
                    'credits': 1500,
                    'price': 50.00,
                    'currency': '$',
                    'per_credit': 0.033,
                    'description': 'Best value for consistent creators',
                    'popular': True,
                    'billing': 'monthly',
                    'features': ['~750,000 words/month', '~750 images/month', '1 MB Storage', 'Priority Support']
                },
                {
                    'id': 'studio_monthly',
                    'name': 'Studio',
                    'credits': 5000,
                    'price': 150.00,
                    'currency': '$',
                    'per_credit': 0.03,
                    'description': 'For teams & publishing workflows',
                    'popular': False,
                    'billing': 'monthly',
                    'features': ['~2,500,000 words/month', '~2,500 images/month', '1 MB Storage', 'Priority+ Support']
                }
            ],
            'yearly': [
                {
                    'id': 'lite_yearly',
                    'name': 'Lite (Yearly)',
                    'credits': 3000,
                    'price': 120.00,
                    'currency': '$',
                    'per_credit': 0.04,
                    'description': 'Long-term casual usage',
                    'popular': False,
                    'billing': 'yearly',
                    'discount': '50% OFF',
                    'features': ['~125,000 words/month', '~125 images/month', '1 MB Storage', 'Standard Support']
                },
                {
                    'id': 'pro_yearly',
                    'name': 'Pro (Yearly)',
                    'credits': 9000,
                    'price': 300.00,
                    'currency': '$',
                    'per_credit': 0.033,
                    'description': 'Best value for power users',
                    'popular': True,
                    'billing': 'yearly',
                    'discount': '50% OFF',
                    'features': ['~375,000 words/month', '~375 images/month', '1 MB Storage', 'Priority Support']
                },
                {
                    'id': 'studio_yearly',
                    'name': 'Studio (Yearly)',
                    'credits': 30000,
                    'price': 900.00,
                    'currency': '$',
                    'per_credit': 0.03,
                    'description': 'For teams & enterprise usage',
                    'popular': False,
                    'billing': 'yearly',
                    'discount': '50% OFF',
                    'features': ['~1,250,000 words/month', '~1,250 images/month', '1 MB Storage', 'Priority+ Support']
                }
            ],
            'packages': []  # Keep for backward compatibility
        }
    
    def create_razorpay_order(self, package_id, user_id):
        """Create Razorpay order for Ku coin purchase matching Penora structure"""
        try:
            packages_data = self.get_credit_packages()
            
            # Find package in either monthly or yearly
            package = None
            for plan_type in ['monthly', 'yearly']:
                if plan_type in packages_data:
                    package = next((p for p in packages_data[plan_type] if p['id'] == package_id), None)
                    if package:
                        break
            
            # Fallback to legacy packages for backward compatibility
            if not package and 'packages' in packages_data:
                package = next((p for p in packages_data['packages'] if p['id'] == package_id), None)
            
            if not package:
                return {'success': False, 'error': 'Invalid Ku coin package'}
            
            if not self.razorpay_client:
                return {'success': False, 'error': 'Razorpay not configured'}
            
            # Convert USD to INR (approximate rate: 1 USD = 83 INR) and then to paise
            usd_to_inr_rate = 83
            amount_inr = package['price'] * usd_to_inr_rate
            amount_paise = int(amount_inr * 100)
            
            order_data = {
                'amount': amount_paise,
                'currency': 'INR',
                'receipt': f"ku_{user_id[:6]}_{package_id[-3:]}_{int(datetime.utcnow().timestamp())}",
                'notes': {
                    'user_id': str(user_id),
                    'package_id': package_id,
                    'ku_coins': str(package['credits']),
                    'plan_type': package.get('billing', 'one-time'),
                    'package_name': package.get('name', package_id)
                }
            }
            
            # Create actual Razorpay order
            order_response = self.razorpay_client.order.create(order_data)
            
            return {
                'success': True,
                'order_id': order_response['id'],
                'amount': order_response['amount'],
                'currency': order_response['currency'],
                'key': self.razorpay_key_id,
                'package': package
            }
            
        except Exception as e:
            logging.error(f"Error creating Razorpay order: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def verify_payment_and_add_credits(self, payment_data):
        """Verify Razorpay payment and add credits to user account"""
        try:
            if not self.razorpay_client:
                return {'success': False, 'error': 'Razorpay not configured'}
            
            # Extract payment details
            payment_id = payment_data.get('payment_id')
            order_id = payment_data.get('order_id')
            signature = payment_data.get('signature')
            user_id = payment_data.get('user_id')
            package_id = payment_data.get('package_id')
            
            # Verify payment signature
            generated_signature = hmac.new(
                self.razorpay_key_secret.encode(),
                f"{order_id}|{payment_id}".encode(),
                hashlib.sha256
            ).hexdigest()
            
            if generated_signature != signature:
                return {'success': False, 'error': 'Payment verification failed'}
            
            packages_data = self.get_credit_packages()
            
            # Find package in either monthly or yearly
            package = None
            for plan_type in ['monthly', 'yearly']:
                if plan_type in packages_data:
                    package = next((p for p in packages_data[plan_type] if p['id'] == package_id), None)
                    if package:
                        break
            
            # Fallback to legacy packages for backward compatibility
            if not package and 'packages' in packages_data:
                package = next((p for p in packages_data['packages'] if p['id'] == package_id), None)
            
            if not package:
                return {'success': False, 'error': 'Invalid package'}
            
            # Add Ku coins to user account
            description = f"Ku coin purchase - {package['credits']} Ku coins ({package.get('name', package_id)} plan)"
            result = self.add_credits(
                user_id=user_id,
                amount=package['credits'],
                description=description,
                transaction_type='Purchase'
            )
            
            if result['success']:
                # Log the payment transaction with price and payment details
                from app import db
                from models import CreditTransaction
                transaction = CreditTransaction.query.get(result['transaction_id'])
                transaction.price = package['price']
                transaction.order_id = order_id
                transaction.payment_id = payment_id
                db.session.commit()
            
            return result
            
        except Exception as e:
            logging.error(f"Error verifying payment: {str(e)}")
            return {'success': False, 'error': str(e)}

# Global instance
credit_service = CreditService()
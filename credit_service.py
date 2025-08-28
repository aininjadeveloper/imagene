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
        """Get available credit packages with enhanced Penora-style pricing tiers"""
        return {
            'packages': [
                {
                    'id': 'starter_50',
                    'credits': 50,
                    'price': 2.99,
                    'currency': '₹',
                    'per_credit': 0.06,
                    'description': 'Perfect for trying out ImageGene',
                    'popular': False,
                    'discount': None,
                    'tier': 'starter',
                    'features': ['Text-to-Image generation', 'Basic image tools', 'Standard quality']
                },
                {
                    'id': 'basic_100',
                    'credits': 100,
                    'price': 5.99,
                    'currency': '₹',
                    'per_credit': 0.06,
                    'description': 'Ideal for small creative projects',
                    'popular': False,
                    'discount': None,
                    'tier': 'basic',
                    'features': ['All starter features', 'Image enhancement', 'Background removal']
                },
                {
                    'id': 'popular_250', 
                    'credits': 250,
                    'price': 12.99,
                    'currency': '₹',
                    'per_credit': 0.05,
                    'description': 'Most popular for content creators',
                    'popular': True,
                    'discount': '13% OFF',
                    'tier': 'popular',
                    'features': ['All basic features', 'AI upscaling', 'Bulk processing', 'Priority support']
                },
                {
                    'id': 'pro_500',
                    'credits': 500, 
                    'price': 23.99,
                    'currency': '₹',
                    'per_credit': 0.05,
                    'description': 'Professional content production',
                    'popular': False,
                    'discount': '20% OFF',
                    'tier': 'pro',
                    'features': ['All popular features', 'Face restoration', 'Advanced models', 'Commercial license']
                },
                {
                    'id': 'enterprise_1000',
                    'credits': 1000,
                    'price': 44.99,
                    'currency': '₹', 
                    'per_credit': 0.04,
                    'description': 'Enterprise-grade image generation',
                    'popular': False,
                    'discount': '25% OFF',
                    'tier': 'enterprise',
                    'features': ['All pro features', 'API access', 'Custom models', 'Dedicated support']
                },
                {
                    'id': 'mega_2500',
                    'credits': 2500,
                    'price': 99.99,
                    'currency': '₹',
                    'per_credit': 0.04,
                    'description': 'Maximum value for heavy users',
                    'popular': False,
                    'discount': '33% OFF',
                    'tier': 'mega',
                    'features': ['All enterprise features', 'Unlimited storage', 'White-label option', 'SLA guarantee']
                }
            ]
        }
    
    def create_razorpay_order(self, package_id, user_id):
        """Create Razorpay order for credit purchase"""
        try:
            packages = self.get_credit_packages()['packages']
            package = next((p for p in packages if p['id'] == package_id), None)
            
            if not package:
                return {'success': False, 'error': 'Invalid package'}
            
            if not self.razorpay_client:
                return {'success': False, 'error': 'Razorpay not configured'}
            
            # Convert to paise (Razorpay uses paise)
            amount_paise = int(package['price'] * 100)
            
            order_data = {
                'amount': amount_paise,
                'currency': 'INR',
                'receipt': f"cr_{user_id[:6]}_{package_id[-3:]}_{int(datetime.utcnow().timestamp())}",
                'notes': {
                    'user_id': str(user_id),
                    'package_id': package_id,
                    'credits': str(package['credits'])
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
            
            packages = self.get_credit_packages()['packages']
            package = next((p for p in packages if p['id'] == package_id), None)
            
            if not package:
                return {'success': False, 'error': 'Invalid package'}
            
            # Add credits to user account
            description = f"Credit purchase - {package['credits']} credits package"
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
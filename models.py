from datetime import datetime
from flask_dance.consumer.storage.sqla import OAuthConsumerMixin
from flask_login import UserMixin
from sqlalchemy import UniqueConstraint

# Import db from the app module after it's defined
def get_db():
    from app import db
    return db

# We'll use a lazy reference to db
class LazyDB:
    @property
    def db(self):
        return get_db()
    
    def __getattr__(self, name):
        return getattr(self.db, name)

db = LazyDB()

# (IMPORTANT) This table is mandatory for Replit Auth, don't drop it.
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.String, primary_key=True)
    email = db.Column(db.String, unique=True, nullable=True)
    first_name = db.Column(db.String, nullable=True)
    last_name = db.Column(db.String, nullable=True)
    profile_image_url = db.Column(db.String, nullable=True)
    
    # KU coins system fields matching Penora architecture
    credits = db.Column(db.Integer, default=50)  # KU coins balance
    original_credits = db.Column(db.Integer, default=50)  # Original KU coins purchased
    total_purchased = db.Column(db.Integer, default=0)  # Total KU coins ever purchased
    total_used = db.Column(db.Integer, default=0)  # Total KU coins ever used
    
    # Plan and billing information
    plan_type = db.Column(db.String, default='free')  # 'free', 'basic', 'pro', 'enterprise'
    subscription_id = db.Column(db.String, nullable=True)  # External subscription ID
    plan_expires_at = db.Column(db.DateTime, nullable=True)  # For paid plans

    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime,
                           default=datetime.now,
                           onupdate=datetime.now)

    # Relationships
    credit_transactions = db.relationship('CreditTransaction', backref='user', lazy=True, cascade='all, delete-orphan')

    def get_display_name(self):
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.first_name:
            return self.first_name
        elif self.email:
            return self.email.split('@')[0]
        return "User"

    def has_ku_coins(self, amount=1):
        """Check if user has enough KU coins"""
        return self.credits >= amount

    def deduct_ku_coins(self, amount=1):
        """Deduct KU coins from user balance"""
        if self.has_ku_coins(amount):
            self.credits -= amount
            self.total_used += amount
            return True
        return False
    
    def add_ku_coins(self, amount=1, is_purchase=True):
        """Add KU coins to user balance"""
        self.credits += amount
        if is_purchase:
            self.total_purchased += amount
            if not self.original_credits:
                self.original_credits = amount
            else:
                self.original_credits += amount
        return True
    
    def get_ku_coin_balance(self):
        """Get current KU coin balance"""
        return self.credits


# (IMPORTANT) This table is mandatory for Replit Auth, don't drop it.
class OAuth(OAuthConsumerMixin, db.Model):
    user_id = db.Column(db.String, db.ForeignKey(User.id))
    browser_session_key = db.Column(db.String, nullable=False)
    user = db.relationship(User)

    __table_args__ = (UniqueConstraint(
        'user_id',
        'browser_session_key',
        'provider',
        name='uq_user_browser_session_key_provider',
    ),)


# Image generation history - Penora style storage system
class ImageGeneration(db.Model):
    __tablename__ = 'image_generations'
    id = db.Column(db.String, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    
    # Generation parameters
    prompt = db.Column(db.Text, nullable=False)
    negative_prompt = db.Column(db.Text, nullable=True)
    creative_type = db.Column(db.String, default='single_image')
    style = db.Column(db.String, nullable=True)
    aspect_ratio = db.Column(db.String, default='1:1')
    
    # Generation settings
    steps = db.Column(db.Integer, default=50)
    guidance_scale = db.Column(db.Float, default=7.5)
    seed = db.Column(db.Integer, nullable=True)
    
    # Result information
    image_filename = db.Column(db.String, nullable=True)
    image_url = db.Column(db.String, nullable=True)
    status = db.Column(db.String, default='pending')  # 'pending', 'completed', 'failed'
    
    # Storage metadata - matching Penora structure
    file_size = db.Column(db.Integer, nullable=True)  # bytes
    dimensions = db.Column(db.String, nullable=True)  # "1024x1024"
    format = db.Column(db.String, default='PNG')
    
    # Timestamps - matching Penora structure
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # KU coins used for this generation
    credits_used = db.Column(db.Integer, default=2)  # KU coins cost
    
    # AI processing history
    processing_time = db.Column(db.Float, nullable=True)  # seconds
    ai_provider = db.Column(db.String, default='DeepInfra')
    model_used = db.Column(db.String, default='SD3.5-Medium')
    
    def to_dict(self):
        return {
            'id': self.id,
            'prompt': self.prompt,
            'negative_prompt': self.negative_prompt,
            'creative_type': self.creative_type,
            'style': self.style,
            'aspect_ratio': self.aspect_ratio,
            'image_filename': self.image_filename,
            'image_url': self.image_url,
            'status': self.status,
            'file_size': self.file_size,
            'dimensions': self.dimensions,
            'format': self.format,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'credits_used': self.credits_used,
            'processing_time': self.processing_time,
            'ai_provider': self.ai_provider,
            'model_used': self.model_used
        }


# Story collections for multi-scene projects
class StoryCollection(db.Model):
    __tablename__ = 'story_collections'
    id = db.Column(db.String, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    genre = db.Column(db.String, nullable=True)
    
    # Collection settings
    total_scenes = db.Column(db.Integer, default=0)
    completed_scenes = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships
    scenes = db.relationship('CollectionScene', backref='collection', lazy=True, cascade='all, delete-orphan')


# Individual scenes within story collections
class CollectionScene(db.Model):
    __tablename__ = 'collection_scenes'
    id = db.Column(db.String, primary_key=True)
    collection_id = db.Column(db.String, db.ForeignKey('story_collections.id'), nullable=False)
    generation_id = db.Column(db.String, db.ForeignKey('image_generations.id'), nullable=True)
    
    scene_number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=True)
    description = db.Column(db.Text, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.now)


# Credit transaction tracking - Penora structure
class CreditTransaction(db.Model):
    __tablename__ = 'credit_transactions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # 'Used', 'Purchase', 'Addition', 'Deduction'
    description = db.Column(db.String(255), nullable=False)
    credits_changed = db.Column(db.Integer, nullable=False)  # Positive for additions, negative for deductions
    credits_after = db.Column(db.Integer, nullable=False)  # Balance after transaction
    price = db.Column(db.Float, nullable=True)  # For purchases
    timestamp = db.Column(db.DateTime, default=datetime.now)
    
    # Additional metadata
    order_id = db.Column(db.String(100), nullable=True)  # For payment orders
    payment_id = db.Column(db.String(100), nullable=True)  # For payment tracking
    
    # Enhanced tracking - Penora style
    ip_address = db.Column(db.String(45), nullable=True)  # IPv4/IPv6 address
    user_agent = db.Column(db.String(255), nullable=True)  # Browser/device info
    session_id = db.Column(db.String(100), nullable=True)  # Session tracking
    api_source = db.Column(db.String(50), default='imagegene')  # Source app


# Payment records for Razorpay transactions
class PaymentRecord(db.Model):
    __tablename__ = 'payment_records'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    
    # Razorpay transaction details
    razorpay_payment_id = db.Column(db.String(100), nullable=False)
    razorpay_order_id = db.Column(db.String(100), nullable=False)
    plan_id = db.Column(db.String(50), nullable=False)
    credits_purchased = db.Column(db.Integer, nullable=False)
    amount_paid = db.Column(db.Float, nullable=False)  # Amount in INR
    currency = db.Column(db.String(3), default='INR')
    status = db.Column(db.String(20), default='pending')  # 'pending', 'completed', 'failed'
    payment_method = db.Column(db.String(20), default='razorpay')
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.now)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    # Additional metadata
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'razorpay_payment_id': self.razorpay_payment_id,
            'razorpay_order_id': self.razorpay_order_id,
            'plan_id': self.plan_id,
            'credits_purchased': self.credits_purchased,
            'amount_paid': self.amount_paid,
            'currency': self.currency,
            'status': self.status,
            'payment_method': self.payment_method,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }
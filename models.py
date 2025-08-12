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
    
    # Authentication info
    auth_provider = db.Column(db.String, default='replit')  # 'replit', 'google', 'email'
    password_hash = db.Column(db.String(256), nullable=True)  # For email registration
    email_verified = db.Column(db.Boolean, default=False)
    
    # Credit system - Penora structure
    credits = db.Column(db.Integer, default=50)  # Current available credits
    original_credits = db.Column(db.Integer, default=50)  # Total credits ever received
    
    # Plan information
    plan_type = db.Column(db.String, default='free')  # 'free', 'basic', 'pro', 'unlimited'
    plan_expires_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime,
                           default=datetime.now,
                           onupdate=datetime.now)

    # Relationships
    generations = db.relationship('ImageGeneration', backref='user', lazy=True, cascade='all, delete-orphan')
    collections = db.relationship('StoryCollection', backref='user', lazy=True, cascade='all, delete-orphan')
    credit_transactions = db.relationship('CreditTransaction', backref='user', lazy=True, cascade='all, delete-orphan')

    def get_display_name(self):
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.first_name:
            return self.first_name
        elif self.email:
            return self.email.split('@')[0]
        return "User"

    def has_credits(self, amount=1):
        return self.credits >= amount

    def deduct_credits(self, amount=1):
        if self.has_credits(amount):
            self.credits -= amount
            return True
        return False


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


# Image generation tracking
class ImageGeneration(db.Model):
    __tablename__ = 'image_generations'
    id = db.Column(db.String, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    
    # Generation parameters
    prompt = db.Column(db.Text, nullable=False)
    negative_prompt = db.Column(db.Text, nullable=True)
    creative_type = db.Column(db.String, default='single_image')  # 'single_image', 'story_collection'
    style = db.Column(db.String, nullable=True)
    aspect_ratio = db.Column(db.String, default='1:1')
    
    # Generation settings
    steps = db.Column(db.Integer, default=50)
    guidance_scale = db.Column(db.Float, default=7.5)
    seed = db.Column(db.Integer, nullable=True)
    
    # Result information
    image_filename = db.Column(db.String, nullable=True)
    image_url = db.Column(db.String, nullable=True)
    generation_status = db.Column(db.String, default='pending')  # 'pending', 'completed', 'failed'
    error_message = db.Column(db.Text, nullable=True)
    
    # Credits and costs
    credits_used = db.Column(db.Integer, default=1)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.now)
    completed_at = db.Column(db.DateTime, nullable=True)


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
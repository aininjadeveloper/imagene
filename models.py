from datetime import datetime

# Import db from main app module
# This will be imported after app initialization
from flask_dance.consumer.storage.sqla import OAuthConsumerMixin
from flask_login import UserMixin
from sqlalchemy import UniqueConstraint


def init_models(db):
    # Define models with the db instance
    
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
        
        # Credit system
        credits = db.Column(db.Integer, default=100)  # Free credits for new users
        total_credits_purchased = db.Column(db.Integer, default=0)
        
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


    class ImageGeneration(db.Model):
        __tablename__ = 'image_generations'
        
        id = db.Column(db.String, primary_key=True)
        user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
        
        # Generation parameters
        prompt = db.Column(db.Text, nullable=False)
        enhanced_prompt = db.Column(db.Text, nullable=True)
        negative_prompt = db.Column(db.Text, nullable=True)
        creative_type = db.Column(db.String, nullable=False)
        mode = db.Column(db.String, default='single')  # 'single' or 'collection'
        
        # Collection context
        story_title = db.Column(db.String, nullable=True)
        scene_number = db.Column(db.Integer, nullable=True)
        collection_id = db.Column(db.String, db.ForeignKey('story_collections.id'), nullable=True)
        
        # Technical parameters
        guidance_scale = db.Column(db.Float, default=7.0)
        steps = db.Column(db.Integer, default=30)
        seed = db.Column(db.Integer, nullable=True)
        width = db.Column(db.Integer, nullable=False)
        height = db.Column(db.Integer, nullable=False)
        
        # Image storage
        filename = db.Column(db.String, nullable=False)
        file_size = db.Column(db.Integer, nullable=True)
        
        # Metadata
        credits_used = db.Column(db.Integer, default=1)
        generation_time = db.Column(db.Float, nullable=True)  # Time in seconds
        
        created_at = db.Column(db.DateTime, default=datetime.now)
        updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


    class StoryCollection(db.Model):
        __tablename__ = 'story_collections'
        
        id = db.Column(db.String, primary_key=True)
        user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
        
        title = db.Column(db.String, nullable=False)
        description = db.Column(db.Text, nullable=True)
        
        # Collection settings
        creative_type = db.Column(db.String, nullable=False)
        total_scenes = db.Column(db.Integer, default=0)
        
        created_at = db.Column(db.DateTime, default=datetime.now)
        updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
        
        # Relationships
        generations = db.relationship('ImageGeneration', backref='collection', lazy=True)


    class CreditTransaction(db.Model):
        __tablename__ = 'credit_transactions'
        
        id = db.Column(db.String, primary_key=True)
        user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
        
        transaction_type = db.Column(db.String, nullable=False)  # 'purchase', 'usage', 'bonus', 'refund'
        amount = db.Column(db.Integer, nullable=False)  # Positive for additions, negative for deductions
        description = db.Column(db.String, nullable=False)
        
        # Payment information (for purchases)
        stripe_payment_intent_id = db.Column(db.String, nullable=True)
        payment_status = db.Column(db.String, nullable=True)
        
        # Generation reference (for usage)
        generation_id = db.Column(db.String, db.ForeignKey('image_generations.id'), nullable=True)
        
        created_at = db.Column(db.DateTime, default=datetime.now)


    class CreditPackage(db.Model):
        __tablename__ = 'credit_packages'
        
        id = db.Column(db.String, primary_key=True)
        name = db.Column(db.String, nullable=False)
        credits = db.Column(db.Integer, nullable=False)
        price_cents = db.Column(db.Integer, nullable=False)  # Price in cents
        stripe_price_id = db.Column(db.String, nullable=True)
        
        # Package details
        description = db.Column(db.String, nullable=True)
        bonus_credits = db.Column(db.Integer, default=0)
        popular = db.Column(db.Boolean, default=False)
        
        active = db.Column(db.Boolean, default=True)
        created_at = db.Column(db.DateTime, default=datetime.now)
        
        @property
        def price_dollars(self):
            return self.price_cents / 100
        
        @property
        def total_credits(self):
            return self.credits + self.bonus_credits
        
        @property
        def value_per_credit(self):
            if self.total_credits > 0:
                return self.price_dollars / self.total_credits
            return 0
    
    # Return all model classes
    return {
        'User': User,
        'OAuth': OAuth,
        'ImageGeneration': ImageGeneration,
        'StoryCollection': StoryCollection,
        'CreditTransaction': CreditTransaction,
        'CreditPackage': CreditPackage
    }
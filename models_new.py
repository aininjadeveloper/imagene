from app import db
from datetime import datetime
from flask_login import UserMixin


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.String, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    credits = db.Column(db.Integer, default=50)
    plan = db.Column(db.String(20), default='free')
    profile_image = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    generations = db.relationship('ImageGeneration', backref='user', lazy=True, cascade='all, delete-orphan')
    projects = db.relationship('Project', backref='user', lazy=True, cascade='all, delete-orphan')


class Project(db.Model):
    __tablename__ = 'projects'
    
    id = db.Column(db.String, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)
    processed_content = db.Column(db.Text)
    instruction_type = db.Column(db.String(50))  # expand, finetune, convert
    file_path = db.Column(db.String(255))
    penora_code = db.Column(db.String(100))  # Reference to Penora project
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    generations = db.relationship('ImageGeneration', backref='project', lazy=True)


class ImageGeneration(db.Model):
    __tablename__ = 'image_generations'
    
    id = db.Column(db.String, primary_key=True)
    prompt = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(255), nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    ref_code = db.Column(db.String(20), nullable=False)
    credits_used = db.Column(db.Integer, default=2)
    is_favorite = db.Column(db.Boolean, default=False)
    creative_type = db.Column(db.String(50))  # single_image, character_design, concept_art
    
    # Generation parameters
    width = db.Column(db.Integer, default=1024)
    height = db.Column(db.Integer, default=1024)
    guidance_scale = db.Column(db.Float, default=7.5)
    num_inference_steps = db.Column(db.Integer, default=50)
    negative_prompt = db.Column(db.Text)
    seed = db.Column(db.Integer)
    
    # Relationships
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    project_id = db.Column(db.String, db.ForeignKey('projects.id'), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'prompt': self.prompt,
            'image_url': self.image_url,
            'ref_code': self.ref_code,
            'credits_used': self.credits_used,
            'is_favorite': self.is_favorite,
            'creative_type': self.creative_type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'user_id': self.user_id,
            'project_id': self.project_id
        }


class PenoraProject(db.Model):
    __tablename__ = 'penora_projects'
    
    id = db.Column(db.String, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    code = db.Column(db.String(100), unique=True, nullable=False)
    content = db.Column(db.Text)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=False)
    last_synced = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'code': self.code,
            'content': self.content,
            'last_synced': self.last_synced.isoformat() if self.last_synced else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
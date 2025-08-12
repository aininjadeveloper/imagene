"""
Storage Service - Penora-style storage system for ImageGene
Handles image generation history, storage management, and metadata tracking
"""

import os
import uuid
import logging
from datetime import datetime
from PIL import Image

class StorageService:
    def __init__(self):
        self.storage_path = 'static/images'
        self.max_storage_mb = 100  # 100MB default storage limit
        os.makedirs(self.storage_path, exist_ok=True)
    
    def save_generation(self, user_id, generation_params, image_data, processing_time=None):
        """Save image generation to storage with complete metadata - Penora style"""
        try:
            from app import db
            from models import ImageGeneration
            
            # Generate unique ID
            generation_id = str(uuid.uuid4())
            
            # Save image file
            filename = f"{generation_id}.png"
            filepath = os.path.join(self.storage_path, filename)
            
            # Write image data
            with open(filepath, 'wb') as f:
                f.write(image_data)
            
            # Get image metadata
            file_size = len(image_data)
            dimensions = self.get_image_dimensions(filepath)
            
            # Create generation record
            generation = ImageGeneration(
                id=generation_id,
                user_id=user_id,
                prompt=generation_params.get('prompt'),
                negative_prompt=generation_params.get('negative_prompt'),
                creative_type=generation_params.get('creative_type', 'single_image'),
                style=generation_params.get('style'),
                aspect_ratio=generation_params.get('aspect_ratio', '1:1'),
                steps=generation_params.get('steps', 50),
                guidance_scale=generation_params.get('guidance_scale', 7.5),
                seed=generation_params.get('seed'),
                image_filename=filename,
                image_url=f"/static/images/{filename}",
                status='completed',
                file_size=file_size,
                dimensions=dimensions,
                format='PNG',
                credits_used=2,
                processing_time=processing_time,
                ai_provider='DeepInfra',
                model_used='SD3.5-Medium',
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            db.session.add(generation)
            db.session.commit()
            
            return {
                'success': True,
                'generation_id': generation_id,
                'filename': filename,
                'url': f"/static/images/{filename}",
                'metadata': {
                    'file_size': file_size,
                    'dimensions': dimensions,
                    'format': 'PNG'
                }
            }
            
        except Exception as e:
            logging.error(f"Error saving generation: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_user_generations(self, user_id, limit=20, offset=0):
        """Get user's generation history - Penora style"""
        try:
            from models import ImageGeneration
            
            generations = ImageGeneration.query.filter_by(user_id=user_id)\
                .order_by(ImageGeneration.created_at.desc())\
                .offset(offset).limit(limit).all()
            
            total_count = ImageGeneration.query.filter_by(user_id=user_id).count()
            
            return {
                'success': True,
                'generations': [gen.to_dict() for gen in generations],
                'total_count': total_count,
                'has_more': (offset + limit) < total_count
            }
            
        except Exception as e:
            logging.error(f"Error getting user generations: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_user_storage_stats(self, user_id):
        """Get user storage statistics - Penora style"""
        try:
            from app import db
            from models import ImageGeneration
            from sqlalchemy import func
            
            stats = db.session.query(
                func.count(ImageGeneration.id).label('total_images'),
                func.sum(ImageGeneration.file_size).label('total_storage'),
                func.sum(ImageGeneration.credits_used).label('total_credits_used')
            ).filter_by(user_id=user_id).first()
            
            total_storage_bytes = stats.total_storage or 0
            total_storage_mb = total_storage_bytes / (1024 * 1024)
            
            return {
                'success': True,
                'stats': {
                    'total_images': stats.total_images or 0,
                    'total_storage_bytes': total_storage_bytes,
                    'total_storage_mb': round(total_storage_mb, 2),
                    'total_credits_used': stats.total_credits_used or 0,
                    'storage_limit_mb': self.max_storage_mb,
                    'storage_used_percent': round((total_storage_mb / self.max_storage_mb) * 100, 1)
                }
            }
            
        except Exception as e:
            logging.error(f"Error getting storage stats: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def delete_generation(self, user_id, generation_id):
        """Delete a generation and its file - Penora style"""
        try:
            from app import db
            from models import ImageGeneration
            
            generation = ImageGeneration.query.filter_by(
                id=generation_id, 
                user_id=user_id
            ).first()
            
            if not generation:
                return {'success': False, 'error': 'Generation not found'}
            
            # Delete file
            if generation.image_filename:
                filepath = os.path.join(self.storage_path, generation.image_filename)
                if os.path.exists(filepath):
                    os.remove(filepath)
            
            # Delete database record
            db.session.delete(generation)
            db.session.commit()
            
            return {'success': True}
            
        except Exception as e:
            logging.error(f"Error deleting generation: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_image_dimensions(self, filepath):
        """Get image dimensions"""
        try:
            with Image.open(filepath) as img:
                return f"{img.width}x{img.height}"
        except Exception:
            return "unknown"
    
    def cleanup_old_generations(self, days=30):
        """Clean up old generations - maintenance function"""
        try:
            from app import db
            from models import ImageGeneration
            from datetime import timedelta
            
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            old_generations = ImageGeneration.query.filter(
                ImageGeneration.created_at < cutoff_date
            ).all()
            
            for gen in old_generations:
                if gen.image_filename:
                    filepath = os.path.join(self.storage_path, gen.image_filename)
                    if os.path.exists(filepath):
                        os.remove(filepath)
                db.session.delete(gen)
            
            db.session.commit()
            return {'success': True, 'cleaned': len(old_generations)}
            
        except Exception as e:
            logging.error(f"Error cleaning up old generations: {str(e)}")
            return {'success': False, 'error': str(e)}

# Global instance
storage_service = StorageService()
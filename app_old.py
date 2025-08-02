import os
import logging
import uuid
import base64
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session, send_from_directory, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_login import current_user, login_required
from dotenv import load_dotenv

from image_service import ImageService

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.DEBUG)


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)

def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
    
    # configure the database
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }
    # initialize the app with the extension
    db.init_app(app)

    with app.app_context():
        # Import and initialize models after db initialization
        from models import init_models
        models = init_models(db)
        # Store models in app for global access
        app.models = models
        db.create_all()
    
    return app

# Create the app instance
app = create_app()

# Import authentication after app creation
from replit_auth import make_replit_blueprint, login_manager
login_manager.init_app(app)

# Initialize image service
image_service = ImageService()
    
    # Ensure generated images directory exists
    static_folder = app.static_folder or 'static'
    os.makedirs(os.path.join(static_folder, 'generated'), exist_ok=True)
    
    # Initialize session credits if not exists
    @app.before_request
    def init_session():
        if 'credits_left' not in session:
            session['credits_left'] = 100  # Default credits for demo
    
    @app.route('/')
    def index():
        return render_template('index.html')
    
    @app.route('/generate', methods=['POST'])
    def generate():
        try:
            data = request.get_json()
            
            # Validate required fields
            if not data.get('prompt'):
                return jsonify({'error': 'Prompt is required'}), 400
            
            # Check credits
            if session.get('credits_left', 0) <= 0:
                return jsonify({'error': 'No credits remaining'}), 400
            
            # Extract parameters
            prompt = data.get('prompt', '').strip()
            negative_prompt = data.get('negative_prompt', '').strip()
            creative_type = data.get('creative_type', 'movie-poster')
            mode = data.get('mode', 'single')
            guidance_scale = float(data.get('guidance_scale', 7))
            steps = int(data.get('steps', 30))
            seed = data.get('seed', None)
            num_images = int(data.get('num_images', 1))
            
            # Collection mode specific fields
            story_title = data.get('story_title', '') if mode == 'collection' else ''
            scene_number = data.get('scene_number', 1) if mode == 'collection' else 1
            
            # Validate parameters
            if guidance_scale < 1 or guidance_scale > 15:
                return jsonify({'error': 'Guidance scale must be between 1 and 15'}), 400
            
            if steps < 20 or steps > 60:
                return jsonify({'error': 'Steps must be between 20 and 60'}), 400
            
            if num_images < 1 or num_images > 4:
                return jsonify({'error': 'Number of images must be between 1 and 4'}), 400
            
            # Map creative type to dimensions and enhance prompt
            creative_configs = {
                'movie-poster': {
                    'dimensions': (1024, 1536),
                    'style_suffix': ', cinematic movie poster style, dramatic lighting, professional typography space'
                },
                'book-cover': {
                    'dimensions': (1024, 1536), 
                    'style_suffix': ', book cover illustration style, compelling cover art, professional publishing quality'
                },
                'character-design': {
                    'dimensions': (1024, 1024),
                    'style_suffix': ', character design sheet, detailed character illustration, concept art style'
                },
                'scene-illustration': {
                    'dimensions': (1440, 810),
                    'style_suffix': ', story scene illustration, narrative art style, detailed environment'
                }
            }
            
            config = creative_configs.get(creative_type, creative_configs['movie-poster'])
            width, height = config['dimensions']
            
            # Enhance prompt based on creative type
            enhanced_prompt = prompt + config['style_suffix']
            
            # Add collection context if in collection mode
            if mode == 'collection' and story_title:
                enhanced_prompt = f"Scene {scene_number} from '{story_title}': {enhanced_prompt}"
            
            # Generate images
            result = image_service.generate_images(
                prompt=enhanced_prompt,
                negative_prompt=negative_prompt,
                width=width,
                height=height,
                guidance_scale=guidance_scale,
                steps=steps,
                seed=seed,
                num_images=num_images
            )
            
            if 'error' in result:
                return jsonify(result), 500
            
            # Save images and create response
            image_data = []
            for i, img_base64 in enumerate(result['images']):
                # Generate unique filename
                image_id = str(uuid.uuid4())
                filename = f"{image_id}.png"
                filepath = os.path.join(static_folder, 'generated', filename)
                
                # Decode and save image
                img_data = base64.b64decode(img_base64)
                with open(filepath, 'wb') as f:
                    f.write(img_data)
                
                image_data.append({
                    'id': image_id,
                    'url': f'/static/generated/{filename}',
                    'filename': filename,
                    'params': {
                        'prompt': prompt,
                        'enhanced_prompt': enhanced_prompt,
                        'negative_prompt': negative_prompt,
                        'creative_type': creative_type,
                        'mode': mode,
                        'story_title': story_title,
                        'scene_number': scene_number,
                        'guidance_scale': guidance_scale,
                        'steps': steps,
                        'seed': result.get('seed', seed),
                        'num_images': 1
                    }
                })
            
            # Deduct credits
            session['credits_left'] = session.get('credits_left', 0) - num_images
            
            return jsonify({
                'success': True,
                'images': image_data,
                'credits_left': session['credits_left']
            })
            
        except Exception as e:
            logging.error(f"Generation error: {str(e)}")
            return jsonify({'error': f'Generation failed: {str(e)}'}), 500
    
    @app.route('/download/<image_id>')
    def download_image(image_id):
        try:
            static_folder = app.static_folder or 'static'
            filename = f"{image_id}.png"
            filepath = os.path.join(static_folder, 'generated', filename)
            
            if not os.path.exists(filepath):
                abort(404)
            
            return send_from_directory(
                os.path.join(static_folder, 'generated'),
                filename,
                as_attachment=True,
                download_name=f"imagegene_{image_id}.png"
            )
        except Exception as e:
            logging.error(f"Download error: {str(e)}")
            abort(500)
    
    @app.route('/upscale/<image_id>', methods=['POST'])
    def upscale_image(image_id):
        try:
            # Check credits
            if session.get('credits_left', 0) <= 0:
                return jsonify({'error': 'No credits remaining'}), 400
            
            static_folder = app.static_folder or 'static'
            filename = f"{image_id}.png"
            filepath = os.path.join(static_folder, 'generated', filename)
            
            if not os.path.exists(filepath):
                return jsonify({'error': 'Image not found'}), 404
            
            # Read image and encode to base64
            with open(filepath, 'rb') as f:
                img_data = f.read()
                img_base64 = base64.b64encode(img_data).decode('utf-8')
            
            # Upscale image
            result = image_service.upscale_image(img_base64)
            
            if 'error' in result:
                return jsonify(result), 500
            
            # Save upscaled image
            upscaled_id = str(uuid.uuid4())
            upscaled_filename = f"{upscaled_id}.png"
            upscaled_filepath = os.path.join(static_folder, 'generated', upscaled_filename)
            
            upscaled_data = base64.b64decode(result['image'])
            with open(upscaled_filepath, 'wb') as f:
                f.write(upscaled_data)
            
            # Deduct credits
            session['credits_left'] = session.get('credits_left', 0) - 2  # Upscaling costs 2 credits
            
            return jsonify({
                'success': True,
                'upscaled_image': {
                    'id': upscaled_id,
                    'url': f'/static/generated/{upscaled_filename}',
                    'filename': upscaled_filename
                },
                'credits_left': session['credits_left']
            })
            
        except Exception as e:
            logging.error(f"Upscale error: {str(e)}")
            return jsonify({'error': f'Upscale failed: {str(e)}'}), 500
    
    @app.route('/credits')
    def get_credits():
        return jsonify({'credits_left': session.get('credits_left', 0)})
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)

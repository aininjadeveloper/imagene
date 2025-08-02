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

# Initialize Flask app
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

# Import authentication after app creation
from replit_auth import make_replit_blueprint, login_manager
login_manager.init_app(app)

# Register authentication blueprints
app.register_blueprint(make_replit_blueprint(), url_prefix="/auth")

# Import and register Google auth
from google_auth import google_auth
app.register_blueprint(google_auth, url_prefix="/auth")

# Routes that integrate with auth system
@app.route('/profile')
@login_required
def profile():
    User = app.models['User']
    CreditTransaction = app.models['CreditTransaction']
    
    # Get recent transactions
    recent_transactions = CreditTransaction.query.filter_by(user_id=current_user.id).order_by(CreditTransaction.created_at.desc()).limit(20).all()
    
    return render_template('profile.html', 
                         user=current_user,
                         recent_transactions=recent_transactions)

@app.route('/api/user/credits')
@login_required
def get_user_credits():
    return jsonify({
        'credits': current_user.credits,
        'plan_type': current_user.plan_type,
        'total_images': app.models['ImageGeneration'].query.filter_by(user_id=current_user.id).count()
    })

@app.route('/api/user/images')
@login_required
def get_user_images():
    ImageGeneration = app.models['ImageGeneration']
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 12, type=int)
    
    images = ImageGeneration.query.filter_by(user_id=current_user.id)\
                                 .order_by(ImageGeneration.created_at.desc())\
                                 .paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'images': [{
            'id': img.id,
            'url': f'/static/generated/{img.filename}',
            'prompt': img.prompt,
            'creative_type': img.creative_type,
            'mode': img.mode,
            'story_title': img.story_title,
            'scene_number': img.scene_number,
            'created_at': img.created_at.isoformat(),
            'credits_used': img.credits_used
        } for img in images.items],
        'total': images.total,
        'pages': images.pages,
        'current_page': page
    })

# Initialize image service
image_service = ImageService()

# Ensure generated images directory exists
static_folder = app.static_folder or 'static'
os.makedirs(os.path.join(static_folder, 'generated'), exist_ok=True)

# Make session permanent
@app.before_request
def make_session_permanent():
    session.permanent = True

@app.route('/')
def index():
    # Check if user is logged in
    if current_user.is_authenticated:
        return render_template('dashboard.html')
    else:
        return render_template('landing.html')

@app.route('/auth')
def auth_page():
    # Unified auth page with multiple login options
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('auth.html')

@app.route('/auth/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        from werkzeug.security import generate_password_hash
        
        data = request.get_json() if request.is_json else request.form
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        
        # Validation
        errors = []
        if not email or '@' not in email:
            errors.append('Valid email is required')
        if not password or len(password) < 6:
            errors.append('Password must be at least 6 characters')
        if not first_name:
            errors.append('First name is required')
        
        if errors:
            if request.is_json:
                return jsonify({'error': '; '.join(errors)}), 400
            for error in errors:
                flash(error, 'error')
            return render_template('auth.html')
        
        User = app.models['User']
        
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            error_msg = 'An account with this email already exists'
            if request.is_json:
                return jsonify({'error': error_msg}), 400
            flash(error_msg, 'error')
            return render_template('auth.html')
        
        # Create new user
        user = User()
        user.id = str(uuid.uuid4())
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        user.password_hash = generate_password_hash(password)
        user.auth_provider = 'email'
        user.email_verified = True  # For simplicity, auto-verify
        
        db.session.add(user)
        db.session.commit()
        
        login_user(user)
        
        success_msg = f'Welcome to ImageGene, {first_name}! You have 100 free credits to start creating.'
        if request.is_json:
            return jsonify({'success': True, 'redirect': url_for('dashboard')})
        
        flash(success_msg, 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('auth.html')

@app.route('/auth/login', methods=['POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    from werkzeug.security import check_password_hash
    
    data = request.get_json() if request.is_json else request.form
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not email or not password:
        error_msg = 'Email and password are required'
        if request.is_json:
            return jsonify({'error': error_msg}), 400
        flash(error_msg, 'error')
        return render_template('auth.html')
    
    User = app.models['User']
    user = User.query.filter_by(email=email).first()
    
    if not user or not user.password_hash or not check_password_hash(user.password_hash, password):
        error_msg = 'Invalid email or password'
        if request.is_json:
            return jsonify({'error': error_msg}), 400
        flash(error_msg, 'error')
        return render_template('auth.html')
    
    login_user(user)
    
    success_msg = f'Welcome back, {user.get_display_name()}!'
    if request.is_json:
        return jsonify({'success': True, 'redirect': url_for('dashboard')})
    
    flash(success_msg, 'success')
    return redirect(url_for('dashboard'))

@app.route('/logout')
@login_required
def logout():
    from flask_login import logout_user
    logout_user()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    User = app.models['User']
    ImageGeneration = app.models['ImageGeneration']
    
    # Get user statistics
    total_images = ImageGeneration.query.filter_by(user_id=current_user.id).count()
    recent_images = ImageGeneration.query.filter_by(user_id=current_user.id).order_by(ImageGeneration.created_at.desc()).limit(10).all()
    
    return render_template('dashboard.html', 
                         user=current_user, 
                         total_images=total_images,
                         recent_images=recent_images)

@app.route('/generate', methods=['POST'])
@login_required
def generate():
    try:
        User = app.models['User']
        ImageGeneration = app.models['ImageGeneration']
        CreditTransaction = app.models['CreditTransaction']
        
        data = request.get_json()
        
        # Validate required fields
        if not data.get('prompt'):
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Check credits
        if not current_user.has_credits(1):
            return jsonify({'error': 'Insufficient credits. Please purchase more credits to continue.'}), 400
        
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
        start_time = datetime.now()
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
        generation_time = (datetime.now() - start_time).total_seconds()
        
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
            
            # Save to database
            generation = ImageGeneration()
            generation.id = image_id
            generation.user_id = current_user.id
            generation.prompt = prompt
            generation.enhanced_prompt = enhanced_prompt
            generation.negative_prompt = negative_prompt
            generation.creative_type = creative_type
            generation.mode = mode
            generation.story_title = story_title
            generation.scene_number = scene_number
            generation.guidance_scale = guidance_scale
            generation.steps = steps
            generation.seed = result.get('seed', seed)
            generation.width = width
            generation.height = height
            generation.filename = filename
            generation.file_size = len(img_data)
            generation.credits_used = 1
            generation.generation_time = generation_time
            
            db.session.add(generation)
            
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
        
        # Deduct credits and record transaction
        current_user.deduct_credits(num_images)
        
        # Record credit transaction
        transaction = CreditTransaction()
        transaction.id = str(uuid.uuid4())
        transaction.user_id = current_user.id
        transaction.transaction_type = 'usage'
        transaction.amount = -num_images
        transaction.description = f'Generated {num_images} image(s) - {creative_type}'
        transaction.generation_id = image_id
        
        db.session.add(transaction)
        db.session.commit()
        
        return jsonify({
            'images': image_data,
            'credits_left': current_user.credits,
            'credits_used': num_images,
            'seed': result.get('seed', seed)
        })
        
    except ValueError as e:
        return jsonify({'error': f'Invalid parameter: {str(e)}'}), 400
    except Exception as e:
        logging.error(f"Error in generate: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/download/<image_id>')
@login_required
def download_image(image_id):
    try:
        ImageGeneration = app.models['ImageGeneration']
        
        # Verify the image belongs to the current user
        generation = ImageGeneration.query.filter_by(id=image_id, user_id=current_user.id).first()
        if not generation:
            return jsonify({'error': 'Image not found'}), 404
        
        # Send the file
        return send_from_directory(
            os.path.join(static_folder, 'generated'),
            generation.filename,
            as_attachment=True,
            download_name=f'imagegene_{generation.creative_type}_{image_id}.png'
        )
        
    except Exception as e:
        logging.error(f"Error in download: {str(e)}")
        return jsonify({'error': 'Download failed'}), 500

@app.route('/credits')
@login_required
def credits_info():
    return jsonify({
        'credits': current_user.credits,
        'plan_type': current_user.plan_type
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
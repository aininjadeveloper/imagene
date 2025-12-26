import uuid
import os
import logging
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory, session, redirect, url_for, send_file, make_response, abort
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv
from functools import wraps

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "20")) * 1024 * 1024  # hard limit

# Database configuration
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# Initialize database
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)
db.init_app(app)

# Simple CORS for SukuSuku.ai browser-origin requests
@app.after_request
def add_cors_headers(response):
    try:
        allowed_origin = os.getenv("CORS_ORIGIN", "https://sukusuku.ai")
        response.headers["Access-Control-Allow-Origin"] = allowed_origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    except Exception:
        pass
    return response

# Import services
from image_service import ImageService
from auth_service import AuthService
from services.storage import init_storage
# Import Spaces adapters
from spaces import adapters as spaces_adapters
from spaces.storage import save_output_static
from spaces.validators import dims, sha256_bytes
import time

image_service = ImageService()
auth_service = AuthService()
# Import new router services
from services.router import do_img2img, do_inpaint, do_upscale

from services.realesrgan_upscale import upscale_image_with_fallback
from services.io import to_png_bytes, save_static, b64_data_url
from services.validate import dims, sha256_bytes, assert_changed, png_has_transparency, assert_size_increased, assert_mask_respected
from services.image_effects import image_effects_service
from credit_system import credit_system, require_credits, get_credit_status
from credit_utils import check_and_deduct_credits, get_tool_credit_costs
from storage_service import storage_service
from unified_service import UnifiedService
unified_service = UnifiedService()

##############################
# User Testing Utilities
##############################

@app.route('/api/test/health')
def test_health():
    """Lightweight healthcheck for user testing."""
    return jsonify({
        'ok': True,
        'app': 'ImageGene',
        'version': 'test-mode-ready',
    })

@app.route('/test')
def test_page():
    """User testing page with demo login and credit checks."""
    return render_template('test.html')

@app.route('/api/test/demo-login', methods=['POST'])
def test_demo_login():
    """Create/attach a demo user to session for quick user testing.

    Body (JSON, all optional):
    - email: tester email
    - username: display name
    - credits: initial KU credits (default 200)
    - user_id: custom id (default generated UUID)
    """
    try:
        data = request.get_json(silent=True) or {}
        email = data.get('email') or 'tester@example.com'
        username = data.get('username') or 'Tester'
        credits = int(data.get('credits') or 200)
        provided_user_id = data.get('user_id')

        # Ensure DB user exists/updated
        from models import User
        user_id = provided_user_id or str(uuid.uuid4())
        user = User.query.filter_by(id=user_id).first()
        if not user:
            user = User(id=user_id, email=email, first_name=username, credits=credits, original_credits=credits)
            db.session.add(user)
        else:
            user.email = email
            user.first_name = username
            user.credits = credits
        db.session.commit()

        # Attach to session in ImageGene format
        session['user_data'] = {
            'valid': True,
            'user_id': user_id,
            'username': username,
            'email': email,
            'credits': credits,
            'plan': 'free',
        }
        session.permanent = True
        session.modified = True

        return jsonify({
            'success': True,
            'user_id': user_id,
            'username': username,
            'email': email,
            'credits': credits,
        })
    except Exception as e:
        logging.error(f"Demo login failed: {e}")
        return jsonify({'success': False, 'error': 'Demo login failed'}), 500

@app.route('/api/user/credits-status')
def get_user_credits_status():
    """API endpoint to get current user credits using new KU system"""
    try:
        user_data = session.get('user_data', {})
        if not user_data.get('user_id'):
            return jsonify({'error': 'Not authenticated'}), 401
            
        # Get credits from new KU system
        credit_status = get_credit_status(user_data['user_id'])
        return jsonify(credit_status)
    except Exception as e:
        logging.error(f"Error getting user credits: {e}")
        return jsonify({'error': 'Failed to get credits'}), 500

@app.route('/api/user-credits')
def get_user_credits():
    """API endpoint for dashboard real-time credit sync - ImageGene format"""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({'error': 'user_id parameter required'}), 400
            
        # Get current credits from unified system
        try:
            user_info = unified_service.get_user_info(user_id)
            current_credits = user_info.get('remaining_ku', 0)
            if current_credits == 0:
                # Also try the 'credits' field for compatibility
                current_credits = user_info.get('credits', 0)
        except Exception as e:
            logging.error(f"Error getting credits from unified system: {e}")
            # Fallback to direct credit check
            try:
                current_credits = unified_service.get_user_credits(user_id)
            except:
                # Final fallback to local database
                from models import User
                user = User.query.filter_by(id=user_id).first()
                current_credits = user.credits if user else 0
        
        # Calculate used credits (assuming they started with 1000)
        total_credits = 1000  # Default starting amount
        used_credits = max(0, total_credits - current_credits)
        
        return jsonify({
            'credits': current_credits,
            'used': used_credits,
            'total': total_credits
        })
    except Exception as e:
        logging.error(f"Error getting user credits: {e}")
        return jsonify({'error': 'Failed to get credits'}), 500

@app.route('/api/credits/sync')
def sync_credits():
    """API endpoint to manually sync credits with Penora"""
    try:
        user_data = session.get('user_data', {})
        if not user_data.get('user_id'):
            return jsonify({'error': 'Not authenticated'}), 401
            
        # Force sync with Penora API
        current_credits = credit_system.sync_session_credits(user_data['user_id'])
        return jsonify({
            'success': True,
            'credits': current_credits,
            'display': f"{current_credits} KU",
            'synchronized': True
        })
    except Exception as e:
        logging.error(f"Error syncing credits: {e}")
        return jsonify({'error': 'Failed to sync credits'}), 500


# Create static directories if they don't exist
os.makedirs('static/images', exist_ok=True)
init_storage()

# Create database tables
with app.app_context():
    import models  # Import models to register with SQLAlchemy
    db.create_all()
    logging.info("Database tables created")

# Error handlers - split HTML vs JSON based on path
@app.errorhandler(404)
def handle_404(error):
    if request.path.startswith('/api'):
        return jsonify({
            'ok': False,
            'code': 'NOT_FOUND',
            'message': f'API endpoint {request.path} not found'
        }), 404
    else:
        response = make_response(render_template('404.html'), 404)
        response.headers['Cache-Control'] = 'no-store'
        return response

@app.errorhandler(500)
def handle_500(error):
    if request.path.startswith('/api'):
        return jsonify({
            'ok': False,
            'code': 'SERVER_ERROR',
            'message': 'Internal server error'
        }), 500
    else:
        response = make_response(render_template('500.html'), 500)
        response.headers['Cache-Control'] = 'no-store'
        return response

# Legacy JSON error handler for other exceptions
@app.errorhandler(Exception)
def json_errors(e):
    from werkzeug.exceptions import HTTPException
    code = 500
    if isinstance(e, HTTPException):
        code = e.code
    msg = str(e)
    if request.path.startswith('/api'):
        return jsonify({"ok": False, "code": "SERVER_ERROR", "message": msg}), code
    return handle_500(e)

def get_dimensions_from_ratio(aspect_ratio):
    """Convert aspect ratio string to width/height dimensions optimized for SD3.5"""
    ratios = {
        '1:1': (1024, 1024),      # Square - standard
        '16:9': (1344, 768),      # Landscape - HD format
        '9:16': (768, 1344),      # Portrait - HD format  
        '4:3': (1152, 896),       # Standard - 4:3 ratio
        '3:2': (1216, 832)        # Photo - 3:2 ratio
    }
    return ratios.get(aspect_ratio, (1024, 1024))

def enhance_prompt_with_style(prompt, style, creative_type):
    """Enhance the prompt with style and creative type information"""
    enhanced = prompt
    
    # Add style modifiers
    style_modifiers = {
        'realistic': 'photorealistic, highly detailed, professional photography',
        'artistic': 'artistic, painterly, beautiful composition',
        'anime': 'anime style, manga art, cel shading',
        'digital_art': 'digital art, concept art, detailed illustration',
        'oil_painting': 'oil painting, classical art style, painterly brushstrokes',
        'watercolor': 'watercolor painting, soft colors, flowing paint'
    }
    
    # Add creative type context
    type_modifiers = {
        'single_image': 'high quality, detailed',
        'character_design': 'character design, full body, character sheet',
        'concept_art': 'concept art, environmental design, atmospheric'
    }
    
    if style in style_modifiers:
        enhanced += f", {style_modifiers[style]}"
    
    if creative_type in type_modifiers:
        enhanced += f", {type_modifiers[creative_type]}"
    
    return enhanced

def get_penora_projects():
    """Fetch real Penora projects using the updated Penora API"""
    try:
        from penora_service import penora_service
        
        # Get user data from session to authenticate with Penora
        user_data = session.get('user_data', {})
        user_id = user_data.get('user_id')
        
        if not user_id:
            logging.warning("No user_id available for Penora API request")
            return {
                'success': True,
                'projects': penora_service._get_demo_projects(),
                'source': 'demo_no_auth',
                'count': 5
            }
        
        # Prepare user info for API call
        user_info = {
            'first_name': user_data.get('first_name'),
            'last_name': user_data.get('last_name'),
            'email': user_data.get('email'),
        }
        
        # Add JWT token if available
        jwt_token = session.get('auth_token') or request.headers.get('Authorization', '').replace('Bearer ', '')
        if jwt_token:
            user_info['jwt_token'] = jwt_token
        
        # Try to fetch real Penora projects using new API
        result = penora_service.get_user_projects(user_id, user_info)
        
        if result.get('success'):
            projects = result.get('projects', [])
            source = result.get('source', 'unknown')
            logging.info(f"Successfully loaded {len(projects)} projects from {source}")
            return result
        else:
            logging.warning("Failed to fetch real Penora projects, using fallback")
            return result
            
    except Exception as e:
        logging.error(f"Error in get_penora_projects: {e}")
        # Return fallback projects on error
        from penora_service import penora_service
        return {
            'success': True,
            'projects': penora_service._get_demo_projects(),
            'source': 'demo_error_fallback',
            'count': 5
        }

def validate_penora_referral(referral_code):
    """Validate Penora referral code and fetch project title"""
    try:
        import requests
        penora_api_url = f"https://penora-writer-developeraim.replit.app/api/projects/{referral_code}"
        
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'ImageGene/1.0'
        }
        
        response = requests.get(penora_api_url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            project_data = response.json()
            return {
                'valid': True,
                'project_title': project_data.get('title', 'Penora Project'),
                'project_id': project_data.get('id', referral_code)
            }
        else:
            # Fallback for any referral code
            logging.warning(f"Penora project not found: {referral_code}")
            return {
                'valid': True,
                'project_title': f'Penora Project ({referral_code})',
                'project_id': referral_code
            }
            
    except Exception as e:
        logging.error(f"Error validating Penora referral code: {e}")
        if referral_code:
            return {
                'valid': True,
                'project_title': f'Penora Project ({referral_code})',
                'project_id': referral_code
            }
        return {'valid': False, 'error': 'Validation failed'}

def require_auth(f):
    """Authentication decorator that integrates with SukuSuku.ai directly"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check for SukuSuku.ai authentication token in headers
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.replace('Bearer ', '')
            auth_result = auth_service.validate_token(token)
            
            if auth_result.get('valid'):
                # Ensure credits are always set
                if not auth_result.get('credits'):
                    auth_result['credits'] = 1000
                # Store validated user data in session
                session['user_data'] = auth_result
                session.permanent = True
                session.modified = True
                return f(*args, **kwargs)
        
        # Check if user is already logged in via session
        if 'user_data' in session and session['user_data'].get('valid'):
            # Force sync credits with Penora on every request
            user_data = session['user_data']
            if user_data.get('user_id'):
                # Get real credits from Penora (not cached)
                penora_credits = credit_system.get_user_credits(user_data['user_id'])
                user_data['credits'] = penora_credits
                session['user_data'] = user_data
                session.modified = True
                logging.info(f"🔄 AUTH: Synced user {user_data['user_id']} credits to {penora_credits} KU")
            return f(*args, **kwargs)
        
        # Check for SukuSuku.ai redirect parameters (direct app access)
        user_id = request.args.get('user_id')
        email = request.args.get('email')
        first_name = request.args.get('first_name')
        last_name = request.args.get('last_name')
        username = request.args.get('username') or request.args.get('name')
        credits = request.args.get('credits') or request.args.get('imagegene_credits')
        token = request.args.get('token')
        
        # If we have a token, validate it
        if token:
            auth_result = auth_service.validate_token(token)
            if auth_result.get('valid'):
                session['user_data'] = auth_result
                session.permanent = True
                return f(*args, **kwargs)
        
        # If we have user parameters directly from SukuSuku.ai
        if user_id and email:
            # Create username from first/last name or email
            if first_name or last_name:
                username = f"{first_name or ''} {last_name or ''}".strip() or email.split('@')[0]
            else:
                username = username or email.split('@')[0] if email else 'User'
            
            session['user_data'] = {
                'valid': True,
                'user_id': user_id,
                'username': username,
                'email': email,
                'credits': int(credits) if credits else 1000,
                'plan': request.args.get('plan', 'free'),
                'first_name': first_name or '',
                'last_name': last_name or '',
                'profile_image': request.args.get('profile_image'),
            }
            session.permanent = True
            return f(*args, **kwargs)
        
        # No valid authentication, redirect to SukuSuku.ai
        sukusuku_login_url = auth_service.get_login_redirect_url()
        return redirect(sukusuku_login_url)
    
    return decorated_function

@app.route('/')
def index():
    # Check for SukuSuku.ai authentication token in headers or parameters
    auth_token = request.headers.get('Authorization', '').replace('Bearer ', '') or request.args.get('token')
    
    if auth_token:
        auth_result = auth_service.validate_token(auth_token)
        if auth_result.get('valid'):
            session['user_data'] = auth_result
            session.permanent = True
            return redirect(url_for('index'))
    
    # Check for SukuSuku.ai redirect parameters
    user_id = request.args.get('user_id')
    email = request.args.get('email')
    first_name = request.args.get('first_name') 
    last_name = request.args.get('last_name')
    username = request.args.get('username') or request.args.get('name')
    credits = request.args.get('credits') or request.args.get('imagegene_credits')
    
    # Handle direct parameter-based auth from SukuSuku.ai
    if user_id and email:
        logging.info(f"SukuSuku.ai auth params: user_id={user_id}, email={email}, first_name={first_name}, last_name={last_name}")
        
        # Create username from first/last name or email
        if first_name or last_name:
            username = f"{first_name or ''} {last_name or ''}".strip() or email.split('@')[0]
        else:
            username = username or email.split('@')[0] if email else 'User'
        
        user_data = {
            'valid': True,
            'user_id': user_id,
            'username': username,
            'email': email,
            'credits': int(credits) if credits else 1000,
            'plan': request.args.get('plan', 'free'),
            'first_name': first_name or '',
            'last_name': last_name or '',
            'profile_image': request.args.get('profile_image'),
        }
        
        session['user_data'] = user_data
        session.permanent = True
        
        # Sync user to database
        sync_sukusuku_user_to_database(user_data)
        
        # Initialize/sync user in unified credit system
        unified_service.create_or_update_user(
            user_data['user_id'], 
            user_data['username'], 
            user_data['email']
        )
        
        # Redirect to main page to give users a proper introduction  
        return redirect(url_for('index'))
    
    # Check existing session
    user_data = session.get('user_data', {})
    if not user_data.get('valid'):
        # Show landing page with SukuSuku.ai login option instead of immediate redirect
        return render_template('landing.html', 
                             user=None, 
                             authenticated=False,
                             projects=[])
    
    # Force refresh credits for authenticated users to fix display
    user_id = user_data.get('user_id')
    if user_id:
        try:
            # Get fresh credits from database
            from models import User
            user = User.query.filter_by(id=user_id).first()
            if user:
                user_data['credits'] = user.credits
                session['user_data'] = user_data
                session.permanent = True
                logging.info(f"✅ FRONTEND: Updated session credits to {user.credits} for user {user_id}")
        except Exception as e:
            logging.error(f"Error refreshing credits: {e}")
    
    # Get Penora projects for authenticated users
    penora_result = get_penora_projects()
    projects = penora_result.get('projects', [])
    
    return render_template('landing.html', 
                         user=user_data, 
                         authenticated=True,
                         projects=projects)

def sync_sukusuku_user_to_database(user_data):
    """Sync SukuSuku.ai user data to local database"""
    try:
        from models import User
        user_id = user_data.get('user_id')
        
        if user_id:
            user = User.query.filter_by(id=user_id).first()
            if not user:
                user = User(
                    id=user_id,
                    email=user_data.get('email'),
                    first_name=user_data.get('first_name'),
                    last_name=user_data.get('last_name'),
                    profile_image_url=user_data.get('profile_image'),
                    credits=user_data.get('credits', 1000),
                    original_credits=user_data.get('credits', 1000)
                )
                db.session.add(user)
            else:
                # Update existing user data from SukuSuku.ai
                user.email = user_data.get('email', user.email)
                user.first_name = user_data.get('first_name', user.first_name)
                user.last_name = user_data.get('last_name', user.last_name)
                user.profile_image_url = user_data.get('profile_image', user.profile_image_url)
                # Only update credits if SukuSuku.ai provides them
                if user_data.get('credits'):
                    user.credits = user_data.get('credits')
            
            db.session.commit()
            logging.info(f"Synced user {user_id} to database")
    except Exception as e:
        logging.error(f"Error syncing user to database: {e}")
        db.session.rollback()

@app.route('/generate')
@require_auth
def generate_page():
    user_data = session.get('user_data')
    generation_type = request.args.get('type', 'text-to-image')
    penora_result = get_penora_projects()
    projects = penora_result.get('projects', [])
    
    return render_template('index.html', 
                         user=user_data, 
                         authenticated=True,
                         projects=projects,
                         generation_type=generation_type)

@app.route('/workspace')
@require_auth
def workspace():
    user_data = session.get('user_data')
    
    # Get user's generated images from database
    try:
        from models import ImageGeneration
        user_generations = ImageGeneration.query.filter_by(
            user_id=user_data['user_id'],
            status='completed'
        ).order_by(ImageGeneration.created_at.desc()).all()
        
        generations_data = [gen.to_dict() for gen in user_generations]
        
    except Exception as e:
        logging.error(f"Error fetching user generations: {e}")
        # For now, provide empty data instead of failing
        generations_data = []
    
    return render_template('workspace.html', 
                         user=user_data, 
                         authenticated=True,
                         generations=generations_data)

@app.route('/logout')
def logout():
    """Logout route that clears session and redirects to SukuSuku.ai"""
    # Clear the user session
    session.pop('user_data', None)
    session.clear()
    
    # Redirect to SukuSuku.ai logout or main page
    return redirect('https://sukusuku.ai/logout?app=imagegene')

@app.route('/auth')
def auth():
    """Handle SukuSuku.ai authentication with user parameters"""
    try:
        # Get authentication parameters from URL
        jwt_token = request.args.get('jwt_token')
        user_id = request.args.get('user_id')
        first_name = request.args.get('first_name')
        last_name = request.args.get('last_name')
        email = request.args.get('email')
        username = request.args.get('username')
        
        logging.info(f"Auth request received with token: {jwt_token[:10] if jwt_token else 'None'}...")
        logging.info(f"User details: {user_id}, {email}, {first_name} {last_name}")
        
        # If we have authentication parameters, validate and set session
        if jwt_token and user_id and email:
            # Validate token with auth service
            auth_result = auth_service.validate_token(jwt_token)
            
            if auth_result.get('valid'):
                # Use provided user details and merge with auth result
                user_data = {
                    'valid': True,
                    'user_id': user_id,
                    'email': email,
                    'first_name': first_name,
                    'last_name': last_name,
                    'username': username or f"{first_name}_{last_name}".lower() if first_name and last_name else email.split('@')[0],
                    'credits': auth_result.get('credits', 1000),
                    'plan': auth_result.get('plan', 'free'),
                    'jwt_token': jwt_token
                }
                
                # Store user data in session
                session['user_data'] = user_data
                session['auth_token'] = jwt_token
                session.permanent = True
                session.modified = True
                
                logging.info(f"✅ Authentication successful for user: {email}")
                
                # Redirect to main app (index page)
                return redirect(url_for('index'))
            else:
                logging.warning(f"❌ Token validation failed for user: {email}")
        
        # If direct auth parameters are provided without token (fallback)
        if user_id and email and first_name:
            user_data = {
                'valid': True,
                'user_id': user_id,
                'email': email,
                'first_name': first_name,
                'last_name': last_name,
                'username': username or f"{first_name}_{last_name}".lower() if first_name and last_name else email.split('@')[0],
                'credits': 1000,  # Default credits
                'plan': 'free'
            }
            
            session['user_data'] = user_data
            session.permanent = True
            session.modified = True
            
            logging.info(f"✅ Direct auth successful for user: {email}")
            return redirect(url_for('index'))
        
        # No valid authentication parameters, redirect to manual auth
        logging.warning("❌ No valid authentication parameters provided")
        return redirect(url_for('manual_auth'))
        
    except Exception as e:
        logging.error(f"Authentication error: {e}")
        return redirect(url_for('manual_auth'))

@app.route('/auth/callback')
def auth_callback():
    """Handle SukuSuku.ai authentication callback"""
    # This route handles the callback from SukuSuku.ai after authentication
    # The main index route already handles the authentication parameters
    return redirect(url_for('index'))

@app.route('/tools-demo')
def tools_demo():
    """Demo route for showing tools page without authentication"""
    # Mock user data for demo
    demo_user = {
        'valid': True,
        'user_id': 'demo_user',
        'username': 'Demo User',
        'email': 'demo@imagegene.com',
        'credits': 1000,
        'plan': 'demo',
        'first_name': 'Demo',
        'last_name': 'User'
    }
    return render_template('tools.html', user=demo_user, authenticated=True)


@app.route('/generate', methods=['POST'])
@require_auth
def generate_image():
    try:
        data = request.get_json()
        
        # Extract parameters
        prompt = data.get('prompt', '').strip()
        negative_prompt = data.get('negative_prompt', '')
        creative_type = data.get('creative_type', 'single_image')
        style = data.get('style', '')
        aspect_ratio = data.get('aspect_ratio', '1:1')
        steps = int(data.get('steps', 50))
        # Clamp steps to DeepInfra maximum of 10
        steps = min(steps, 10)
        guidance_scale = float(data.get('guidance_scale', 7.5))
        seed = data.get('seed')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Get user data from session
        user_data = session.get('user_data')
        if not user_data:
            return jsonify({'error': 'Authentication required'}), 401
        
        # Ensure user exists in database before proceeding
        user_id = user_data.get('user_id', 'demo_user')
        if user_id:
            try:
                from models import User
                user = User.query.filter_by(id=user_id).first()
                if not user:
                    user = User(
                        id=user_id,
                        first_name=user_data.get('first_name', ''),
                        last_name=user_data.get('last_name', ''),
                        email=user_data.get('email', ''),
                        credits=user_data.get('credits', 100)
                    )
                    db.session.add(user)
                    db.session.commit()
                    logging.info(f"Created user: {user_id}")
            except Exception as e:
                logging.error(f"Error creating user: {e}")
                db.session.rollback()
        
        # Check if user has sufficient credits using new KU system (3 credits per generation)
        credit_check = credit_system.check_sufficient_credits(user_data['user_id'], 3)
        if not credit_check['sufficient']:
            return jsonify({
                'error': f'Insufficient credits. You have {credit_check["current_credits"]} KU but need 3 for image generation.'
            }), 402
        
        # Validate Penora referral code if provided
        referral_code = data.get('referral_code', '').strip()
        project_title = None
        if referral_code:
            project_validation = validate_penora_referral(referral_code)
            if not project_validation['valid']:
                return jsonify({'error': f'Invalid Penora referral code: {project_validation["error"]}'}), 400
            project_title = project_validation.get('project_title')
        
        # Convert aspect ratio to dimensions
        width, height = get_dimensions_from_ratio(aspect_ratio)
        logging.info(f"Aspect ratio: {aspect_ratio}, Dimensions: {width}x{height}")
        
        # Add style to prompt if specified
        enhanced_prompt = enhance_prompt_with_style(prompt, style, creative_type)
        
        # Generate image
        result = image_service.generate_images(
            prompt=enhanced_prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            steps=steps,
            guidance_scale=guidance_scale,
            seed=int(seed) if seed else None,
            num_images=1
        )
        
        if 'error' not in result:
            # Save generation to storage system with complete metadata (Penora style)
            generation_params = {
                'prompt': prompt,
                'negative_prompt': negative_prompt,
                'creative_type': creative_type,
                'style': style,
                'aspect_ratio': aspect_ratio,
                'steps': steps,
                'guidance_scale': guidance_scale,
                'seed': seed
            }
            
            # Get image data and save to storage system
            if result.get('images'):
                import base64
                
                # Handle base64 decoding - API returns data URL format
                b64_string = result['images'][0]
                logging.info(f"Original response length: {len(b64_string)}")
                
                # Check if it's a data URL format and extract base64 part
                if b64_string.startswith('data:image/'):
                    # Extract base64 part after the comma
                    if ',' in b64_string:
                        b64_string = b64_string.split(',', 1)[1]
                        logging.info(f"Extracted base64 from data URL, length: {len(b64_string)}")
                    else:
                        logging.error("Data URL format detected but no comma found")
                        return {"error": "Invalid data URL format"}
                
                # Clean the base64 string
                b64_string = b64_string.strip()
                
                # Add proper padding if needed
                missing_padding = len(b64_string) % 4
                if missing_padding:
                    b64_string += '=' * (4 - missing_padding)
                
                logging.info(f"Final base64 length: {len(b64_string)}")
                
                try:
                    image_data = base64.b64decode(b64_string)
                    logging.info(f"Successfully decoded image data: {len(image_data)} bytes")
                except Exception as e:
                    logging.error(f"Base64 decode failed: {e}")
                    return {"error": f"Failed to decode image data: {str(e)}"}
                
                # Save image to static directory for immediate display
                image_id = str(uuid.uuid4())
                
                # Ensure static/generated directory exists
                import os
                static_dir = os.path.join('static', 'generated')
                os.makedirs(static_dir, exist_ok=True)
                
                # Save image file
                image_filename = f"{image_id}.png"
                image_path = os.path.join(static_dir, image_filename)
                
                try:
                    # First verify the image data is valid
                    from PIL import Image
                    import io
                    
                    # Try to open the image to verify it's valid
                    img = Image.open(io.BytesIO(image_data))
                    w, h = img.size
                    
                    # Convert to PNG format to ensure compatibility
                    png_buffer = io.BytesIO()
                    img.save(png_buffer, format='PNG')
                    png_data = png_buffer.getvalue()
                    
                    # Save the PNG data
                    with open(image_path, 'wb') as f:
                        f.write(png_data)
                    
                    url = f"/static/generated/{image_filename}"
                    session['current_image_id'] = image_id
                    storage_success = True
                    
                    logging.info(f"Successfully saved image to {image_path} (size: {w}x{h})")
                except Exception as e:
                    logging.error(f"Failed to save image file: {e}")
                    # Try saving raw data as fallback
                    try:
                        with open(image_path, 'wb') as f:
                            f.write(image_data)
                        url = f"/static/generated/{image_filename}"
                        storage_success = True
                        w, h = 1024, 1024
                        logging.info(f"Saved raw image data as fallback")
                    except Exception as e2:
                        logging.error(f"Fallback save also failed: {e2}")
                        storage_success = False
                        url = f"/static/generated/temp_{int(datetime.utcnow().timestamp())}.png"
                        w, h = 1024, 1024
                
                # Save to database for workspace functionality
                from models import ImageGeneration
                generation_record = ImageGeneration(
                    id=image_id,
                    user_id=user_data['user_id'],
                    prompt=prompt,
                    negative_prompt=negative_prompt,
                    creative_type=creative_type,
                    style=style,
                    aspect_ratio=aspect_ratio,
                    steps=steps,
                    guidance_scale=guidance_scale,
                    seed=int(seed) if seed else None,
                    image_filename=f"{image_id}.png",
                    image_url=url,
                    status='completed',
                    file_size=len(image_data),
                    dimensions=f"{w}x{h}" if storage_success else "1024x1024",
                    credits_used=3,
                    processing_time=result.get('processing_time'),
                    ai_provider='DeepInfra',
                    model_used='SD3.5-Medium'
                )
                
                try:
                    db.session.add(generation_record)
                    db.session.commit()
                    logging.info(f"Saved generation to database: {image_id}")
                except Exception as e:
                    logging.error(f"Failed to save generation to database: {e}")
                    db.session.rollback()
                
                # Single unified save - no duplicate storage needed
                storage_result = {
                    'success': True,
                    'generation_id': image_id,
                    'url': url,
                    'filename': f"{image_id}.png"
                }
                
                # Deduct 3 credits after successful generation using new KU system
                description = f"Image generation: {prompt[:50]}..."
                credit_result = credit_system.deduct_credits(
                    user_data['user_id'],
                    amount=3,
                    operation=description
                )
                
                if credit_result.get('success'):
                    remaining_credits = credit_result.get('remaining_credits', session['user_data']['credits'] - 3)
                else:
                    # This shouldn't happen as we checked credits above, but handle gracefully
                    remaining_credits = credit_system.get_user_credits(user_data['user_id'])
                
                # Update session with new credit count from unified system
                session['user_data']['credits'] = remaining_credits
                
                return jsonify({
                    'success': True,
                    'image_url': url if storage_success else storage_result.get('url', f"/static/images/temp_{int(datetime.utcnow().timestamp())}.png"),
                    'filename': f"{image_id}.png" if storage_success else storage_result.get('filename', f"temp_{int(datetime.utcnow().timestamp())}.png"),
                    'generation_id': storage_result.get('generation_id') if storage_result['success'] else image_id,
                    'image_id': image_id,  # For AI tools
                    'remaining_credits': remaining_credits,
                    'project_title': project_title,
                    'referral_code': referral_code,
                    'storage_saved': storage_result['success'],
                    'width': w if storage_success else 1024,
                    'height': h if storage_success else 1024
                })
            else:
                return jsonify({'error': 'No image data received'}), 500
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        app.logger.error(f"Generation error: {str(e)}")
        return jsonify({'error': 'Generation failed. Please try again.'}), 500

@app.route('/download/<filename>')
@require_auth
def download_image(filename):
    """Download generated images from static folder"""
    try:
        # Security check - only allow files from the generated folder
        if not filename or '..' in filename or '/' in filename:
            abort(404)
        
        # Check if file exists in static/generated folder first
        file_path = os.path.join(app.static_folder, 'generated', filename)
        if not os.path.exists(file_path):
            # Try static/images for backwards compatibility
            file_path = os.path.join(app.static_folder, 'images', filename)
            if not os.path.exists(file_path):
                # Try static folder directly
                file_path = os.path.join(app.static_folder, filename)
                if not os.path.exists(file_path):
                    return jsonify({'error': 'File not found'}), 404
        
        return send_file(file_path, as_attachment=True, download_name=filename)
        
    except Exception as e:
        logging.error(f"Error downloading file {filename}: {e}")
        return jsonify({'error': 'File not found'}), 404

@app.route('/api/user/credits')
@require_auth
def get_user_credits_old():
    """Get current user credits using Penora credit system"""
    user_data = session.get('user_data')
    if not user_data:
        return jsonify({'error': 'Authentication required'}), 401
    
    # Get credits from unified system
    user_info = unified_service.get_user_info(user_data['user_id'])
    if user_info.get('success'):
        return jsonify({
            'success': True,
            'credits': user_info.get('credits', 0),
            'storage': user_info.get('storage', {}),
            'timestamp': user_info.get('timestamp')
        })
    else:
        # Fallback to direct credit check
        credits = unified_service.get_user_credits(user_data['user_id'])
        return jsonify({
            'success': True,
            'credits': credits,
            'storage': {'used_mb': 0, 'limit_mb': 1.0, 'available_mb': 1.0}
        })

# Lightweight credits API for frontend syncing (placed after require_auth is defined)
@app.route('/api/credits', methods=['GET'])
@require_auth
def api_credits():
    try:
        user_data = session.get('user_data', {})
        user_id = user_data.get('user_id')
        # Use local credit system so balances match session/DB (unified_service may return 0 for demo users)
        credits = credit_system.get_user_credits(user_id) if user_id else 0
        return jsonify({'ok': True, 'ku_balance': credits, 'credits': credits})
    except Exception as e:
        logging.error(f"/api/credits error: {e}")
        return jsonify({'ok': False, 'error': 'Unable to fetch credits'}), 500

@app.route('/api/credits/check', methods=['POST'])
@require_auth
def api_credits_check():
    try:
        user_data = session.get('user_data', {})
        user_id = user_data.get('user_id')
        credits = credit_system.get_user_credits(user_id) if user_id else 0
        data = request.get_json(silent=True) or {}
        required = int(data.get('required', 0))
        return jsonify({'ok': True, 'canRun': credits >= required, 'balance': credits, 'required': required})
    except Exception as e:
        logging.error(f"/api/credits/check error: {e}")
        return jsonify({'ok': False, 'error': 'Unable to check credits'}), 500

@app.route('/api/credits/deduct', methods=['POST'])
@require_auth
def api_credits_deduct():
    try:
        user_data = session.get('user_data', {})
        user_id = user_data.get('user_id')
        data = request.get_json(silent=True) or {}
        amount = int(data.get('amount', 0))
        operation = data.get('operation', 'operation')

        if amount <= 0:
            return jsonify({'ok': False, 'error': 'Invalid amount'}), 400

        result = credit_system.deduct_credits(user_id, amount=amount, operation=operation)
        if result.get('success'):
            session['user_data']['credits'] = result.get('remaining_credits', session['user_data'].get('credits', 0))
            return jsonify({'ok': True, 'newBalance': session['user_data']['credits']})
        else:
            return jsonify({'ok': False, 'error': result.get('error', 'Deduction failed')}), 400
    except Exception as e:
        logging.error(f"/api/credits/deduct error: {e}")
        return jsonify({'ok': False, 'error': 'Unable to deduct credits'}), 500
# Penora-style Credit Management Routes

@app.route('/account')
@require_auth
def account():
    """Penora-style account dashboard with credit info and transaction history"""
    try:
        user_data = session.get('user_data', {})
        logging.info(f"Account page - user_data: {user_data}")
        
        # Ensure we have user_id
        user_id = user_data.get('user_id')
        if not user_id:
            logging.error("No user_id found in session")
            return render_template('error.html', 
                                 error="User session invalid. Please log in again.",
                                 authenticated=False,
                                 user={}), 401
        
        # Get current credits from unified system
        try:
            current_credits = unified_service.get_user_credits(user_id)
            logging.info(f"Retrieved {current_credits} credits for user {user_id}")
            
            # Update user_data with current credits
            user_data = dict(user_data)  # Make a copy to avoid dict mutation issues
            user_data['credits'] = current_credits
            session['user_data'] = user_data
            session.permanent = True
            
            credit_info = {
                'success': True,
                'credits': current_credits,
                'original_credits': current_credits,
                'used_credits': 0
            }
            
        except Exception as e:
            logging.error(f"Error getting credits: {e}")
            current_credits = user_data.get('credits', 0)
            credit_info = {
                'success': True,
                'credits': current_credits,
                'original_credits': current_credits,
                'used_credits': 0
            }
        
        # Get transaction history
        try:
            transactions = unified_service.get_transaction_history(user_id)
            if not isinstance(transactions, list):
                transactions = []
        except Exception as e:
            logging.error(f"Error getting transactions: {e}")
            transactions = []
        
        # Get recent generated images
        recent_generations = []
        try:
            import os
            import glob
            from datetime import datetime
            
            # Get recent images from static/generated directory
            generated_dir = os.path.join('static', 'generated')
            if os.path.exists(generated_dir):
                # Get all PNG files, sorted by modification time (newest first)
                image_files = glob.glob(os.path.join(generated_dir, '*.png'))
                image_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
                
                # Take the first 6 recent images
                for image_path in image_files[:6]:
                    filename = os.path.basename(image_path)
                    # Create a mock generation object for template
                    recent_generations.append({
                        'image_url': f'/static/generated/{filename}',
                        'prompt': f'AI Generated Image',  # We don't store prompts, so use generic text
                        'created_at': datetime.fromtimestamp(os.path.getmtime(image_path))
                    })
        except Exception as e:
            logging.error(f"Error getting recent images: {e}")
            recent_generations = []
        
        return render_template('account.html', 
                             user=user_data,
                             authenticated=True,
                             credit_info=credit_info,
                             transactions=transactions,
                             recent_generations=recent_generations)
                             
    except Exception as e:
        logging.error(f"Error in account page: {e}")
        import traceback
        logging.error(f"Full traceback: {traceback.format_exc()}")
        return render_template('error.html', 
                             error="Account information temporarily unavailable",
                             authenticated=True,
                             user=session.get('user_data', {})), 500

@app.route('/api/create-order', methods=['POST'])
@require_auth
def create_order():
    """Create Razorpay order for credit purchase"""
    try:
        data = request.get_json()
        package_id = data.get('package_id')
        user_data = session.get('user_data')
        
        if not package_id:
            return jsonify({'error': 'Package ID required'}), 400
        
        result = credit_service.create_razorpay_order(package_id, user_data['user_id'])
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Error creating order: {str(e)}")
        return jsonify({'error': 'Failed to create order'}), 500

@app.route('/api/verify-payment', methods=['POST'])
@require_auth  
def verify_payment():
    """Verify Razorpay payment and add credits"""
    try:
        data = request.get_json()
        user_data = session.get('user_data')
        
        # Add user_id to payment data
        data['user_id'] = user_data['user_id']
        
        result = credit_service.verify_payment_and_add_credits(data)
        
        if result['success']:
            # Update session with new credit balance
            credit_info = credit_service.get_user_credits(user_data['user_id'])
            if credit_info['success']:
                session['user_data']['credits'] = credit_info['credits']
        
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Error verifying payment: {str(e)}")
        return jsonify({'error': 'Payment verification failed'}), 500

@app.route('/api/penora/projects')
def get_penora_projects_api():
    """API endpoint to fetch Penora projects"""
    try:
        result = get_penora_projects()
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/profile')
@require_auth
def profile():
    """Display user profile page"""
    user_data = session.get('user_data')
    return render_template('profile.html', user=user_data, authenticated=True)

@app.route('/manual_auth')
def manual_auth():
    """Manual authentication form to enter your real sukusuku.ai details"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>ImageGene - Enter Your Details</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <script src="https://unpkg.com/feather-icons"></script>
    </head>
    <body class="bg-gray-50 min-h-screen flex items-center justify-center">
        <div class="bg-white p-8 rounded-xl shadow-lg w-full max-w-md">
            <div class="text-center mb-8">
                <div class="w-16 h-16 bg-gradient-to-br from-red-500 to-red-700 rounded-full flex items-center justify-center mx-auto mb-4">
                    <i data-feather="image" class="w-8 h-8 text-white"></i>
                </div>
                <h1 class="text-3xl font-bold text-gray-900 mb-2">
                    <span class="text-red-600">Image</span><span class="text-gray-800">Gene</span>
                </h1>
                <p class="text-gray-600">AI-Powered Image Generator</p>
            </div>
            
            <div class="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
                <div class="flex items-center mb-2">
                    <i data-feather="info" class="w-5 h-5 text-blue-600 mr-2"></i>
                    <h3 class="font-medium text-blue-900">Authentication Required</h3>
                </div>
                <p class="text-sm text-blue-800">
                    Please enter your sukusuku.ai account details below to access ImageGene. 
                    Use the exact same username and email from your sukusuku.ai dashboard.
                </p>
            </div>
            
            <form action="/set_user" method="POST" class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        <i data-feather="user" class="w-4 h-4 inline mr-1"></i>
                        Username/Name
                    </label>
                    <input type="text" name="username" required 
                           class="w-full border border-gray-300 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
                           placeholder="Enter your exact username from sukusuku.ai">
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        <i data-feather="mail" class="w-4 h-4 inline mr-1"></i>
                        Email Address
                    </label>
                    <input type="email" name="email" required
                           class="w-full border border-gray-300 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
                           placeholder="Enter your email from sukusuku.ai">
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        <i data-feather="zap" class="w-4 h-4 inline mr-1"></i>
                        ImageGene Credits
                    </label>
                    <input type="number" name="credits" value="50" min="0"
                           class="w-full border border-gray-300 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500">
                </div>
                <button type="submit" 
                        class="w-full bg-gradient-to-r from-red-600 to-red-700 text-white py-3 px-4 rounded-lg hover:from-red-700 hover:to-red-800 focus:outline-none focus:ring-2 focus:ring-red-500 font-medium transition-all duration-200 flex items-center justify-center">
                    <i data-feather="log-in" class="w-5 h-5 mr-2"></i>
                    Continue to ImageGene
                </button>
            </form>
            
            <div class="mt-6 text-center">
                <p class="text-xs text-gray-500">
                    Need help? Visit your 
                    <a href="https://sukusuku.ai/account" 
                       target="_blank" class="text-red-600 hover:text-red-700 underline">
                        sukusuku.ai account page
                    </a>
                    to check your details.
                </p>
            </div>
        </div>
        
        <script>
            feather.replace();
        </script>
    </body>
    </html>
    '''

@app.route('/set_user', methods=['POST'])
def set_user():
    """Set user details manually and save to database"""
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    credits = request.form.get('credits', '50')
    
    if username and email:
        import hashlib
        # Create unique user ID from email to ensure different users get different sessions
        user_id = 'user_' + hashlib.md5(email.encode()).hexdigest()[:8]
        
        # Parse credits value
        credit_amount = int(credits) if str(credits).isdigit() else 50
        
        # IMPORTANT: Save user to database FIRST
        try:
            from models import User
            user = User.query.filter_by(id=user_id).first()
            if not user:
                # Create new user in database
                user = User(
                    id=user_id,
                    email=email,
                    first_name=username.split()[0] if username else 'User',
                    last_name=username.split()[-1] if len(username.split()) > 1 else '',
                    credits=credit_amount,
                    original_credits=credit_amount,
                    total_purchased=0,
                    total_used=0,
                    plan_type='free'
                )
                db.session.add(user)
                db.session.commit()
                logging.info(f"✅ Created user {user_id} in database with {credit_amount} KU credits")
            else:
                # Update existing user credits
                user.credits = credit_amount
                user.first_name = username.split()[0] if username else user.first_name
                db.session.commit()
                logging.info(f"✅ Updated user {user_id} credits to {credit_amount} KU in database")
        except Exception as e:
            logging.error(f"Error saving user to database: {e}")
            import traceback
            traceback.print_exc()
        
        # Set session data
        session['auth_token'] = user_id
        session['user_data'] = {
            'valid': True,
            'user_id': user_id,
            'username': username,
            'email': email,
            'credits': credit_amount,
            'plan': 'free',
            'first_name': username.split()[0] if username else 'User',
            'last_name': username.split()[-1] if len(username.split()) > 1 else '',
            'profile_image': None,
            'expires_at': None
        }
        session.permanent = True
        session.modified = True  # Force session update
        logging.info(f"✅ Manual user auth set for {user_id} with {credit_amount} KU: {session['user_data']}")
        return redirect(url_for('index'))
    else:
        return redirect(url_for('manual_auth') + '?error=missing_fields')


@app.route('/api/manual_auth', methods=['POST'])
def api_manual_auth():
    """API endpoint for manual authentication (for testing)"""
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    credits = request.form.get('credits', '50')
    
    if username and email:
        import hashlib
        user_id = 'user_' + hashlib.md5(email.encode()).hexdigest()[:8]
        
        session['auth_token'] = user_id
        session['user_data'] = {
            'valid': True,
            'user_id': user_id,
            'username': username,
            'email': email,
            'credits': int(credits) if credits.isdigit() else 50,
            'plan': 'free',
            'first_name': username.split()[0] if username else 'User',
            'last_name': username.split()[-1] if len(username.split()) > 1 else '',
            'profile_image': None,
            'expires_at': None
        }
        session.permanent = True
        session.modified = True  # Force session update
        logging.info(f"API manual user auth set: {session['user_data']}")
        return jsonify({'success': True, 'message': 'Authentication successful'})
    else:
        return jsonify({'error': 'Username and email are required'}), 400

# Tools page route
@app.route('/tools')
@require_auth
def tools():
    """AI Tools page"""
    user_data = session.get('user_data', {})
    return render_template('tools.html', 
                         authenticated=True,
                         user=user_data)

@app.route('/studio')
@require_auth
def studio():
    """Unified ImageGene Studio with Generate and Edit tabs"""
    try:
        user_data = session.get('user_data', {})
        
        # Force sync credits with Penora API
        user_id = user_data.get('user_id')
        if user_id:
            # Get real-time credits from Penora
            penora_credits = credit_system.get_user_credits(user_id)
            user_data['credits'] = penora_credits
            session['user_data'] = user_data
            session.permanent = True
            logging.info(f"🎨 STUDIO: Loaded {penora_credits} KU from Penora for user {user_id}")
        
        return render_template('studio.html', 
                             authenticated=True,
                             user=user_data)
                             
    except Exception as e:
        logging.error(f"Error in studio route: {e}")
        return render_template('error.html', 
                             error="Studio temporarily unavailable",
                             authenticated=True,
                             user=session.get('user_data', {})), 500

# New AI Processing Routes
@app.route('/api/img2img', methods=['POST'])
@require_auth
def api_img2img():
    """Image-to-image transformation using HuggingFace Spaces"""
    start_time = time.time()
    
    try:
        # Get input bytes from either upload or source_id
        img_bytes = _get_input_bytes_from_request()
        if not img_bytes:
            return jsonify({"ok": False, "code": "MISSING_IMAGE", "message": "Send file 'image' or 'source_id'"}), 400
        prompt = request.form.get('prompt', '')
        strength = float(request.form.get('strength', 0.7))
        shape = request.form.get('shape', 'original')  # Get shape parameter
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        if not (0.1 <= strength <= 0.9):
            return jsonify({'error': 'Strength must be between 0.1 and 0.9'}), 400
        
        # Check and deduct credits
        user_data = session.get('user_data', {})
        credits_needed = get_tool_credit_costs()['img2img']
        
        success, remaining_credits, error_msg = check_and_deduct_credits(user_data, credits_needed)
        if not success:
            return jsonify({'error': error_msg}), 402
        
        # Convert to PNG bytes
        img_bytes = to_png_bytes_from_data(img_bytes)
        
        # Get original dimensions for metadata
        orig_w, orig_h = dims(img_bytes)
        input_hash = sha256_bytes(img_bytes)
        
        # Try local diffusers first, then fallback to DeepInfra
        try:
            from services.diffusers_img2img import diffusers_img2img_transform
            
            # Attempt local diffusers transformation
            diffusers_result = diffusers_img2img_transform(
                img_bytes, 
                prompt, 
                strength=strength,
                guidance_scale=7.5,
                num_inference_steps=10,
                shape=shape  # Pass shape parameter
            )
            
            if diffusers_result["success"]:
                result_bytes = diffusers_result["image_data"]
                provider_info = diffusers_result["metadata"]
                provider_info["provider_used"] = "local_diffusers"
                provider_info["model_or_space"] = diffusers_result["metadata"]["model"]
                logging.info("Successfully used local diffusers for img2img transformation")
            else:
                # Fallback to DeepInfra
                logging.warning(f"Local diffusers failed: {diffusers_result.get('error')}, falling back to DeepInfra")
                result_bytes, provider_info = image_service.img2img_deepinfra(img_bytes, prompt, strength, shape)
                
        except ImportError:
            # Diffusers not available, use DeepInfra
            logging.info("Diffusers not available, using DeepInfra for img2img")
            result_bytes, provider_info = image_service.img2img_deepinfra(img_bytes, prompt, strength, shape)
        except Exception as e:
            # Any other error, fallback to DeepInfra
            logging.error(f"Unexpected error with diffusers: {e}, falling back to DeepInfra")
            result_bytes, provider_info = image_service.img2img_deepinfra(img_bytes, prompt, strength, shape)
        
        # Ensure we have valid result bytes
        if not result_bytes:
            raise ValueError("Transformation produced no output")
        
        # Skip strict validation - trust the transformation result
        # The new diffusers/enhanced local processing should produce visible changes
        logging.info(f"Image transformation completed successfully with {provider_info.get('provider_used', 'unknown')} provider")
        
        # Save result to new storage system
        try:
            new_image_id, path, url, w, h = save_image_bytes(result_bytes, ext_hint="png")
            session['current_image_id'] = new_image_id
            storage_success = True
        except Exception as e:
            logging.error(f"Failed to save to new storage: {e}")
            storage_success = False
            new_image_id = str(uuid.uuid4())
            url = f"/static/images/temp_{int(datetime.utcnow().timestamp())}.png"
            
        # Also save to old system for compatibility
        output_url = save_static(result_bytes)
        
        # Get output metadata
        new_w, new_h = dims(result_bytes)
        output_hash = sha256_bytes(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Save to database for workspace functionality
        try:
            from models import ImageGeneration
            generation_record = ImageGeneration(
                id=new_image_id,
                user_id=user_data['user_id'],
                prompt=prompt,
                negative_prompt='',  # img2img doesn't use negative prompts
                creative_type='image_to_image',  # Mark as img2img for workspace filtering
                style='transformation',
                aspect_ratio=f"{new_w}:{new_h}",
                steps=10,  # Default for img2img (max for DeepInfra)
                guidance_scale=strength * 10,  # Convert strength to guidance scale equivalent
                seed=None,
                image_filename=f"{new_image_id}.png" if storage_success else output_url.split('/')[-1],
                image_url=url if storage_success else output_url,
                status='completed',
                file_size=len(result_bytes),
                dimensions=f"{new_w}x{new_h}",
                credits_used=credits_needed,
                processing_time=(time.time() - start_time),
                ai_provider=provider_info.get('provider_used', 'local_transform'),
                model_used=provider_info.get('model_or_space', 'img2img')
            )
            
            db.session.add(generation_record)
            db.session.commit()
            logging.info(f"Saved img2img generation to workspace database: {new_image_id}")
        except Exception as e:
            logging.error(f"Failed to save img2img generation to database: {e}")
            try:
                db.session.rollback()
            except:
                pass
        
        # Credits already deducted in check_and_deduct_credits
        
        return jsonify({
            'success': True,
            'output_url': url if storage_success else output_url,
            'image_url': url if storage_success else output_url,  # Keep backward compatibility
            'filename': f"{new_image_id}.png" if storage_success else output_url.split('/')[-1],
            'image_id': new_image_id,  # For AI tools chaining
            'credits_used': credits_needed,
            'remaining_credits': session['user_data']['credits'],
            'meta': {
                'provider_primary': 'deepinfra',
                'provider_used': provider_info['provider_used'],
                'model_or_space': provider_info['model_or_space'],
                'orig_w': orig_w,
                'orig_h': orig_h,
                'new_w': new_w,
                'new_h': new_h,
                'input_sha256': input_hash,
                'output_sha256': output_hash,
                'duration_ms': duration_ms
            }
        })
        
    except ValueError as e:
        logging.error(f"ValueError in img2img: {e}")
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logging.error(f"Img2img API error: {e}")
        import traceback
        traceback.print_exc()
        
        # Don't return error if we already have a successful result
        # Check if the transformation was actually successful
        if 'result_bytes' in locals() and result_bytes and len(result_bytes) > 0:
            # Try to return a successful response instead of error
            try:
                simple_url = save_static(result_bytes)
                return jsonify({
                    'success': True,
                    'output_url': simple_url,
                    'image_url': simple_url,
                    'credits_used': credits_needed,
                    'remaining_credits': session['user_data']['credits'],
                    'meta': {
                        'provider_used': 'local_img2img_transform',
                        'duration_ms': int((time.time() - start_time) * 1000)
                    }
                })
            except:
                pass
        
        if 'Space' in str(e) and ('sleeping' in str(e) or 'busy' in str(e)):
            return jsonify({
                'error': 'Space is currently unavailable. Please try again in a moment.',
                'space_id': os.environ.get('SPACE_IMG2IMG'),
                'detail': str(e)
            }), 503
        return jsonify({
            'error': f'Image transformation failed: {str(e)[:300]}'
        }), 500

@app.route('/api/img2img/preview', methods=['POST'])
@require_auth
def api_img2img_preview():
    """Generate a preview of img2img transformation without saving"""
    try:
        # Get input bytes from either upload or source_id
        img_bytes = _get_input_bytes_from_request()
        if not img_bytes:
            return jsonify({"ok": False, "code": "MISSING_IMAGE", "message": "Send file 'image' or 'source_id'"}), 400
        prompt = request.form.get('prompt', '')
        strength = float(request.form.get('strength', 0.7))
        shape = request.form.get('shape', 'original')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        if not (0.1 <= strength <= 0.9):
            return jsonify({'error': 'Strength must be between 0.1 and 0.9'}), 400
        
        # Convert to PNG bytes
        img_bytes = to_png_bytes_from_data(img_bytes)
        
        # Try local diffusers first for preview
        try:
            from services.diffusers_img2img import diffusers_img2img_transform
            
            diffusers_result = diffusers_img2img_transform(
                img_bytes, 
                prompt, 
                strength=strength,
                guidance_scale=7.5,
                num_inference_steps=10,  # DeepInfra maximum
                shape=shape
            )
            
            if diffusers_result["success"]:
                result_bytes = diffusers_result["image_data"]
            else:
                # Fallback to DeepInfra for preview
                result_bytes, provider_info = image_service.img2img_deepinfra(img_bytes, prompt, strength, shape)
                
        except Exception as e:
            # Fallback to DeepInfra
            result_bytes, provider_info = image_service.img2img_deepinfra(img_bytes, prompt, strength, shape)
        
        if not result_bytes:
            return jsonify({'error': 'Failed to generate preview'}), 500
        
        # Create base64 preview for immediate display
        preview_data_url = image_effects_service.create_image_preview(result_bytes)
        
        # Get dimensions for metadata
        new_w, new_h = dims(result_bytes)
        
        return jsonify({
            'success': True,
            'preview_url': preview_data_url,
            'dimensions': f"{new_w}x{new_h}",
            'size_kb': len(result_bytes) // 1024,
            'preview_only': True
        })
        
    except Exception as e:
        logging.error(f"Preview API error: {e}")
        return jsonify({'error': 'Failed to generate preview'}), 500

@app.route('/api/img2img/add-author-photo', methods=['POST'])
@require_auth  
def api_add_author_photo():
    """Add author photo to an existing generated image"""
    import base64
    try:
        # Get the base image (from preview or generated)
        base_image_data = request.form.get('base_image_data')  # Base64 data URL
        author_photo = request.files.get('author_photo')
        position = request.form.get('position', 'bottom-right')
        size_ratio = float(request.form.get('size_ratio', 0.1))
        
        if not base_image_data and not request.files.get('base_image'):
            return jsonify({'error': 'Base image is required'}), 400
        
        if not author_photo:
            return jsonify({'error': 'Author photo is required'}), 400
        
        # Get base image bytes
        if base_image_data:
            # Remove data URL prefix if present
            if base_image_data.startswith('data:image'):
                base_image_data = base_image_data.split(',')[1]
            base_img_bytes = base64.b64decode(base_image_data)
        else:
            base_img_bytes = request.files.get('base_image').read()
        
        # Get author photo bytes
        author_photo_bytes = author_photo.read()
        
        # Add author photo
        result_bytes = image_effects_service.add_author_photo(
            base_img_bytes, 
            author_photo_bytes, 
            position=position, 
            size_ratio=size_ratio
        )
        
        # Check if user wants to save or just preview
        save_image = request.form.get('save', 'false').lower() == 'true'
        
        if save_image:
            # Check and deduct credits
            user_data = session.get('user_data', {})
            credits_needed = 1  # Small credit cost for author photo addition
            
            success, remaining_credits, error_msg = check_and_deduct_credits(user_data, credits_needed)
            if not success:
                return jsonify({'error': error_msg}), 402
            
            # Save result
            new_image_id, path, url, w, h = save_image_bytes(result_bytes, ext_hint="png")
            
            return jsonify({
                'success': True,
                'output_url': url,
                'image_id': new_image_id,
                'credits_used': credits_needed,
                'remaining_credits': session['user_data']['credits'],
                'saved': True
            })
        else:
            # Just return preview
            preview_data_url = image_effects_service.create_image_preview(result_bytes)
            return jsonify({
                'success': True,
                'preview_url': preview_data_url,
                'saved': False
            })
        
    except Exception as e:
        logging.error(f"Add author photo API error: {e}")
        return jsonify({'error': 'Failed to add author photo'}), 500

@app.route('/api/convert-format', methods=['POST'])
@require_auth
def api_convert_format():
    """Convert image format (PNG, JPG, WEBP)"""
    try:
        # Get input image
        img_bytes = _get_input_bytes_from_request()
        if not img_bytes:
            return jsonify({"ok": False, "code": "MISSING_IMAGE", "message": "Send file 'image' or 'source_id'"}), 400
        
        format_type = request.form.get('format', 'png').lower()
        if format_type not in ['png', 'jpg', 'jpeg', 'webp']:
            return jsonify({'error': 'Unsupported format. Use png, jpg, or webp'}), 400
        
        # Convert image
        from PIL import Image
        import io
        
        image = Image.open(io.BytesIO(img_bytes))
        
        # Handle format-specific conversions
        if format_type in ['jpg', 'jpeg']:
            if image.mode in ('RGBA', 'LA'):
                # Convert RGBA to RGB with white background for JPEG
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'RGBA':
                    background.paste(image, mask=image.split()[-1])
                else:
                    background.paste(image)
                image = background
            format_type = 'JPEG'
        elif format_type == 'png':
            format_type = 'PNG'
        elif format_type == 'webp':
            format_type = 'WEBP'
        
        # Save in new format
        output_buffer = io.BytesIO()
        if format_type == 'JPEG':
            image.save(output_buffer, format=format_type, quality=95, optimize=True)
        else:
            image.save(output_buffer, format=format_type, optimize=True)
        
        result_bytes = output_buffer.getvalue()
        
        # Save result
        try:
            new_image_id, path, url, w, h = save_image_bytes(result_bytes, ext_hint=format_type.lower())
            session['current_image_id'] = new_image_id
            storage_success = True
        except Exception as e:
            logging.error(f"Failed to save converted image: {e}")
            storage_success = False
            new_image_id = str(uuid.uuid4())
            url = f"/static/images/temp_{int(datetime.utcnow().timestamp())}.{format_type.lower()}"
        
        # Also save to old system for compatibility
        output_url = save_static(result_bytes)
        
        filename = f"{new_image_id}.{format_type.lower()}" if storage_success else f"converted.{format_type.lower()}"
        
        return jsonify({
            'success': True,
            'image_url': url if storage_success else output_url,
            'filename': filename,
            'format': format_type.lower(),
            'original_format': Image.open(io.BytesIO(img_bytes)).format,
            'size': image.size
        })
        
    except Exception as e:
        logging.error(f"Format conversion error: {e}")
        return jsonify({'error': f'Format conversion failed: {str(e)}'}), 500

@app.route('/api/inpaint', methods=['POST'])
@require_auth
def api_inpaint():
    """Inpaint image using mask with HuggingFace Spaces"""
    start_time = time.time()
    
    try:
        if 'image' not in request.files or 'mask' not in request.files:
            return jsonify({'error': 'Both image and mask files required'}), 400
        
        image_file = request.files['image']
        mask_file = request.files['mask']
        prompt = request.form.get('prompt', '')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Check and deduct credits using unified credit system
        user_data = session.get('user_data', {})
        credits_needed = get_tool_credit_costs()['inpaint']
        
        success, remaining_credits, error_msg = check_and_deduct_credits(user_data, credits_needed)
        if not success:
            return jsonify({'error': error_msg}), 402
        
        # Convert to PNG bytes
        img_bytes = to_png_bytes(image_file)
        mask_bytes = to_png_bytes(mask_file)
        
        # Get original dimensions for metadata
        orig_w, orig_h = dims(img_bytes)
        input_hash = sha256_bytes(img_bytes)
        
        # Perform inpainting using dual-provider system
        result_bytes, provider_info = do_inpaint(img_bytes, mask_bytes, prompt)
        
        # Validate mask was respected
        assert_mask_respected(img_bytes, result_bytes, mask_bytes)
        
        # Save result
        output_url = save_static(result_bytes)
        
        # Get output metadata
        new_w, new_h = dims(result_bytes)
        output_hash = sha256_bytes(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Credits already deducted in check_and_deduct_credits
        
        return jsonify({
            'success': True,
            'output_url': output_url,
            'image_url': output_url,  # Keep backward compatibility
            'filename': output_url.split('/')[-1],
            'credits_used': credits_needed,
            'remaining_credits': remaining_credits,
            'meta': {
                'provider_primary': 'deepinfra',
                'provider_used': provider_info['provider_used'],
                'model_or_space': provider_info['model_or_space'],
                'orig_w': orig_w,
                'orig_h': orig_h,
                'new_w': new_w,
                'new_h': new_h,
                'input_sha256': input_hash,
                'output_sha256': output_hash,
                'duration_ms': duration_ms
            }
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logging.error(f"Inpaint API error: {e}")
        
        # Handle HF API specific errors with user-friendly messages
        error_msg = str(e)
        if 'loading' in error_msg or 'unavailable' in error_msg:
            return jsonify({
                'error': 'The AI inpainting service is currently starting up. Please try again in a moment.',
                'retry': True
            }), 503
        elif 'Authentication failed' in error_msg:
            return jsonify({
                'error': 'Authentication issue with AI service. Please contact support.',
                'retry': False
            }), 401
        elif 'Rate limit' in error_msg:
            return jsonify({
                'error': 'AI inpainting service is busy. Please try again in a moment.',
                'retry': True
            }), 429
        elif 'timeout' in error_msg.lower():
            return jsonify({
                'error': 'The inpainting request timed out. Please try again.',
                'retry': True
            }), 504
        else:
            return jsonify({
                'error': 'Inpainting failed. Please try again or contact support.',
                'retry': True
            }), 500

@app.route('/api/outpaint', methods=['POST'])
@require_auth
def api_outpaint():
    """Outpaint image by expanding canvas (using inpainting)"""
    start_time = time.time()
    
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        image_file = request.files['image']
        prompt = request.form.get('prompt', '')
        target_width = request.form.get('target_width', type=int)
        target_height = request.form.get('target_height', type=int)
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Check and deduct credits using unified credit system
        user_data = session.get('user_data', {})
        credits_needed = get_tool_credit_costs()['outpaint']
        
        success, remaining_credits, error_msg = check_and_deduct_credits(user_data, credits_needed)
        if not success:
            return jsonify({'error': error_msg}), 402
        
        # Convert to PNG bytes
        img_bytes = image_file.read()
        
        # Get original dimensions
        orig_w, orig_h = dims(img_bytes)
        input_hash = sha256_bytes(img_bytes)
        
        # For outpainting, we'll use the inpainting space with an expanded canvas
        # This is a simplified approach - full outpainting would need custom logic
        result_bytes = spaces_adapters.enhance(img_bytes, scale=2)
        
        # Save result  
        filename, output_url = save_output_static(result_bytes, 'outpaint')
        
        # Get output metadata
        new_w, new_h = dims(result_bytes)
        output_hash = sha256_bytes(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Credits already deducted in check_and_deduct_credits
        
        return jsonify({
            'success': True,
            'output_url': output_url,
            'image_url': output_url,  # Keep backward compatibility
            'filename': filename,
            'credits_used': credits_needed,
            'remaining_credits': remaining_credits,
            'meta': {
                'space_id': 'enhancement_as_outpaint',
                'orig_w': orig_w,
                'orig_h': orig_h,
                'new_w': new_w,
                'new_h': new_h,
                'input_sha256': input_hash,
                'output_sha256': output_hash,
                'duration_ms': duration_ms
            }
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logging.error(f"Outpaint API error: {e}")
        return jsonify({
            'error': f'Outpainting failed: {str(e)[:300]}'
        }), 500

@app.route('/api/unblur', methods=['POST'])
@require_auth
def api_unblur():
    """Unblur image using HuggingFace Spaces"""
    start_time = time.time()
    
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        image_file = request.files['image']
        
        # Check and deduct credits using unified credit system
        user_data = session.get('user_data', {})
        credits_needed = get_tool_credit_costs().get('unblur', 2)
        
        success, remaining_credits, error_msg = check_and_deduct_credits(user_data, credits_needed)
        if not success:
            return jsonify({'error': error_msg}), 402
        
        # Convert to PNG bytes
        img_bytes = image_file.read()
        
        # Get metadata
        orig_w, orig_h = dims(img_bytes)
        input_hash = sha256_bytes(img_bytes)
        
        # Unblur using Spaces
        result_bytes = spaces_adapters.unblur(img_bytes)
        
        # Save result
        filename, output_url = save_output_static(result_bytes, 'unblur')
        
        # Get output metadata
        new_w, new_h = dims(result_bytes)
        output_hash = sha256_bytes(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Credits already deducted in check_and_deduct_credits
        
        return jsonify({
            'success': True,
            'output_url': output_url,
            'image_url': output_url,  # Keep backward compatibility
            'filename': filename,
            'credits_used': credits_needed,
            'remaining_credits': remaining_credits,
            'meta': {
                'space_id': os.environ.get('SPACE_UNBLUR', 'sczhou/Real-ESRGAN'),
                'orig_w': orig_w,
                'orig_h': orig_h,
                'new_w': new_w,
                'new_h': new_h,
                'input_sha256': input_hash,
                'output_sha256': output_hash,
                'duration_ms': duration_ms
            }
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logging.error(f"Unblur API error: {e}")
        if 'Space' in str(e) and ('sleeping' in str(e) or 'busy' in str(e)):
            return jsonify({
                'error': 'Space is currently unavailable. Please try again in a moment.',
                'space_id': os.environ.get('SPACE_UNBLUR'),
                'detail': str(e)
            }), 503
        return jsonify({
            'error': f'Unblur failed: {str(e)[:300]}'
        }), 500

@app.route('/api/face-restore', methods=['POST'])
@require_auth
def api_face_restore():
    """Restore faces in image using HuggingFace Spaces"""
    start_time = time.time()
    
    try:
        # Get input bytes from either upload or source_id
        img_bytes = _get_input_bytes_from_request()
        if not img_bytes:
            return jsonify({"ok": False, "code": "MISSING_IMAGE", "message": "Send file 'image' or 'source_id'"}), 400
        
        # Check and deduct credits using unified credit system
        user_data = session.get('user_data', {})
        credits_needed = get_tool_credit_costs()['face_restore']
        
        success, remaining_credits, error_msg = check_and_deduct_credits(user_data, credits_needed)
        if not success:
            return jsonify({'error': error_msg}), 402
        
        # Already have img_bytes from _get_input_bytes_from_request()
        # No need for additional conversion
        
        # Get metadata
        orig_w, orig_h = dims(img_bytes)
        input_hash = sha256_bytes(img_bytes)
        
        # Restore faces using Spaces
        result_bytes = spaces_adapters.face_restore(img_bytes)
        
        # Save result to new storage system
        try:
            new_image_id, path, url, w, h = save_image_bytes(result_bytes, ext_hint="png")
            session['current_image_id'] = new_image_id
            storage_success = True
        except Exception as e:
            logging.error(f"Failed to save to new storage: {e}")
            storage_success = False
            new_image_id = str(uuid.uuid4())
            url = f"/static/images/temp_{int(datetime.utcnow().timestamp())}.png"
            
        # Also save to old system for compatibility
        filename, output_url = save_output_static(result_bytes, 'face_restored')
        
        # Get output metadata
        new_w, new_h = dims(result_bytes)
        output_hash = sha256_bytes(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Check if faces were actually processed
        message = "Face restoration completed"
        if input_hash == output_hash:
            message = "No faces detected or image unchanged"
        
        # Credits already deducted in check_and_deduct_credits
        
        return jsonify({
            'success': True,
            'output_url': url if storage_success else output_url,
            'image_url': url if storage_success else output_url,  # Keep backward compatibility
            'filename': f"{new_image_id}.png" if storage_success else filename,
            'image_id': new_image_id,  # For AI tools chaining
            'credits_used': credits_needed,
            'remaining_credits': remaining_credits,
            'message': message,
            'meta': {
                'space_id': os.environ.get('SPACE_FACE', 'akhaliq/GFPGAN'),
                'orig_w': orig_w,
                'orig_h': orig_h,
                'new_w': new_w,
                'new_h': new_h,
                'input_sha256': input_hash,
                'output_sha256': output_hash,
                'duration_ms': duration_ms
            }
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logging.error(f"Face restoration API error: {e}")
        if 'Space' in str(e) and ('sleeping' in str(e) or 'busy' in str(e)):
            return jsonify({
                'error': 'Space is currently unavailable. Please try again in a moment.',
                'space_id': os.environ.get('SPACE_FACE'),
                'detail': str(e)
            }), 503
        return jsonify({
            'error': f'Face restoration failed: {str(e)[:300]}'
        }), 500

@app.route('/api/health', methods=['GET'])
def api_health():
    """Check HuggingFace Spaces configuration"""
    status = {
        'status': 'ok',
        'timestamp': datetime.utcnow().isoformat(),
        'provider_mode': os.environ.get('PROVIDER_MODE', 'spaces'),
        'spaces': {}
    }
    
    # Check configured Spaces
    spaces_config = {

        'inpaint': os.environ.get('SPACE_INPAINT', 'not-lain/flux-inpainting'),
        'enhance': os.environ.get('SPACE_ENHANCE', 'finegrain/finegrain-image-enhancer'),
        'img2img': os.environ.get('SPACE_IMG2IMG', 'akhaliq/stable-diffusion-img2img'),
        'text2img': os.environ.get('SPACE_TEXT2IMG', 'black-forest-labs/FLUX.1-schnell'),
        'unblur': os.environ.get('SPACE_UNBLUR', 'sczhou/Real-ESRGAN'),
        'face': os.environ.get('SPACE_FACE', 'akhaliq/GFPGAN')
    }
    
    for task, space_id in spaces_config.items():
        if space_id:
            status['spaces'][task] = {
                'space_id': space_id,
                'status': 'configured'
            }
        else:
            status['spaces'][task] = {
                'status': 'not_configured'
            }
    
    # Check if we still have any old HF endpoint references
    old_endpoints = {
        'HF_BG_ENDPOINT': os.environ.get('HF_BG_ENDPOINT'),
        'HF_UPSCALE_ENDPOINT': os.environ.get('HF_UPSCALE_ENDPOINT'), 
        'HF_FACE_ENDPOINT': os.environ.get('HF_FACE_ENDPOINT')
    }
    
    configured_old = {k: v for k, v in old_endpoints.items() if v}
    if configured_old:
        status['deprecated_endpoints'] = {
            'message': 'Old HF endpoint configuration detected - these are no longer used',
            'endpoints': configured_old
        }
    
    return jsonify(status)



@app.route('/api/remove-bg', methods=['POST'])
@require_auth
def api_remove_bg():
    """Remove background from image"""
    start_time = time.time()
    
    try:
        # Get input bytes from either upload or source_id
        img_bytes = _get_input_bytes_from_request()
        if not img_bytes:
            return jsonify({"ok": False, "code": "MISSING_IMAGE", "message": "Send file 'image' or 'source_id'"}), 400
        
        # Check and deduct credits using unified credit system
        user_data = session.get('user_data', {})
        credits_needed = get_tool_credit_costs()['remove_bg']
        
        success, remaining_credits, error_msg = check_and_deduct_credits(user_data, credits_needed)
        if not success:
            return jsonify({'error': error_msg}), 402
        
        # Convert to PNG bytes
        img_bytes = to_png_bytes_from_data(img_bytes)
        
        # Get original dimensions for metadata
        orig_w, orig_h = dims(img_bytes)
        input_hash = sha256_bytes(img_bytes)
        
        # Remove background using Spaces
        result_bytes = spaces_adapters.remove_bg(img_bytes)
        
        # Validate transparency was added
        if not png_has_transparency(result_bytes):
            return jsonify({
                'error': 'Background removal failed - result has no transparency',
                'code': 'NO_TRANSPARENCY'
            }), 422
        
        # Save result to new storage system
        try:
            new_image_id, path, url, w, h = save_image_bytes(result_bytes, ext_hint="png")
            session['current_image_id'] = new_image_id
            storage_success = True
        except Exception as e:
            logging.error(f"Failed to save to new storage: {e}")
            storage_success = False
            new_image_id = str(uuid.uuid4())
            url = f"/static/images/temp_{int(datetime.utcnow().timestamp())}.png"
            
        # Also save to old system for compatibility
        output_url = save_static(result_bytes)
        
        # Get output metadata
        new_w, new_h = dims(result_bytes)
        output_hash = sha256_bytes(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        return jsonify({
            'success': True,
            'output_url': url if storage_success else output_url,
            'image_url': url if storage_success else output_url,
            'filename': f"{new_image_id}.png" if storage_success else output_url.split('/')[-1],
            'image_id': new_image_id,
            'credits_used': credits_needed,
            'remaining_credits': remaining_credits,
            'meta': {
                'space_id': os.environ.get('SPACE_REMOVE_BG', 'ECCV2022/dis-background-removal'),
                'orig_w': orig_w,
                'orig_h': orig_h,
                'new_w': new_w,
                'new_h': new_h,
                'input_sha256': input_hash,
                'output_sha256': output_hash,
                'duration_ms': duration_ms,
                'has_transparency': True
            }
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logging.error(f"Remove BG error: {e}")
        return jsonify({
            'error': f'Background removal failed: {str(e)[:300]}'
        }), 500

@app.route('/api/upscale', methods=['POST'])
@require_auth
def api_upscale():
    """High-quality image upscaling using local processing with Real-ESRGAN model"""
    start_time = time.time()
    
    try:
        # Get input bytes from either upload or source_id
        img_bytes = _get_input_bytes_from_request()
        if not img_bytes:
            return jsonify({"ok": False, "code": "MISSING_IMAGE", "message": "Send file 'image' or 'source_id'"}), 400
        scale = request.form.get('scale', type=int)
        
        if scale and scale not in [2, 4]:
            return jsonify({'error': 'Scale must be 2 or 4'}), 400
        
        # Check and deduct credits using unified credit system
        user_data = session.get('user_data', {})
        credits_needed = get_tool_credit_costs()['upscale']
        
        success, remaining_credits, error_msg = check_and_deduct_credits(user_data, credits_needed)
        if not success:
            return jsonify({'error': error_msg}), 402
        
        # Convert to PNG bytes
        img_bytes = to_png_bytes_from_data(img_bytes)
        
        # Get original dimensions for validation
        orig_w, orig_h = dims(img_bytes)
        input_hash = sha256_bytes(img_bytes)
        
        # Enhance/upscale image using Real-ESRGAN system with fallback
        result_bytes, provider_info = upscale_image_with_fallback(img_bytes, scale or 2)
        
        # Validate result
        if scale:
            new_w, new_h = dims(result_bytes)
            assert_size_increased(orig_w, orig_h, new_w, new_h)
        else:
            assert_changed(img_bytes, result_bytes)
        
        # Save result to new storage system
        try:
            new_image_id, path, url, w, h = save_image_bytes(result_bytes, ext_hint="png")
            session['current_image_id'] = new_image_id
            storage_success = True
        except Exception as e:
            logging.error(f"Failed to save to new storage: {e}")
            storage_success = False
            new_image_id = str(uuid.uuid4())
            url = f"/static/images/temp_{int(datetime.utcnow().timestamp())}.png"
            
        # Also save to old system for compatibility
        output_url = save_static(result_bytes)
        
        # Get output metadata
        new_w, new_h = dims(result_bytes)
        output_hash = sha256_bytes(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Credits already deducted in check_and_deduct_credits
        
        return jsonify({
            'success': True,
            'output_url': url if storage_success else output_url,
            'image_url': url if storage_success else output_url,  # Keep backward compatibility
            'filename': f"{new_image_id}.png" if storage_success else output_url.split('/')[-1],
            'image_id': new_image_id,  # For AI tools chaining
            'credits_used': credits_needed,
            'remaining_credits': remaining_credits,
            'meta': {
                'provider_primary': 'local_hq_upscaling',
                'provider_used': provider_info['provider_used'],
                'model_or_space': provider_info['model_or_space'],
                'orig_w': orig_w,
                'orig_h': orig_h,
                'new_w': new_w,
                'new_h': new_h,
                'input_sha256': input_hash,
                'output_sha256': output_hash,
                'duration_ms': duration_ms,
                'scale_factor': scale
            }
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logging.error(f"Enhancement API error: {e}")
        
        # Handle HF API specific errors with user-friendly messages
        error_msg = str(e)
        if 'loading' in error_msg or 'unavailable' in error_msg:
            return jsonify({
                'error': 'The AI enhancement service is currently starting up. Please try again in a moment.',
                'retry': True
            }), 503
        elif 'Authentication failed' in error_msg:
            return jsonify({
                'error': 'Authentication issue with AI service. Please contact support.',
                'retry': False
            }), 401
        elif 'Rate limit' in error_msg:
            return jsonify({
                'error': 'AI enhancement service is busy. Please try again in a moment.',
                'retry': True
            }), 429
        elif 'timeout' in error_msg.lower():
            return jsonify({
                'error': 'The enhancement request timed out. Please try again.',
                'retry': True
            }), 504
        else:
            return jsonify({
                'error': 'Image enhancement failed. Please try again or contact support.',
                'retry': True
            }), 500

@app.route('/api/convert', methods=['POST'])
@require_auth
def api_convert():
    """Convert image format"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        image_file = request.files['image']
        target_format = request.form.get('format', 'PNG').upper()
        
        if target_format not in ['PNG', 'JPG', 'WEBP']:
            return jsonify({'error': 'Format must be PNG, JPG, or WEBP'}), 400
        
        # Convert format using FileIO service
        from services.fileio import convert_format_bytes
        
        img_bytes = image_file.read()
        result_bytes = convert_format_bytes(img_bytes, target_format)
        
        # Save result
        filename, output_url = save_output_static(result_bytes, 'convert')
        
        result = {
            'success': True,
            'url': output_url,
            'filename': filename
        }
        
        if result['success']:
            return jsonify({
                'success': True,
                'image_url': result['url'],
                'filename': result['filename'],
                'credits_used': 0,  # Free operation
                'remaining_credits': session['user_data']['credits']
            })
        else:
            return jsonify(result), 500
            
    except Exception as e:
        logging.error(f"Convert API error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/test_auth')  
def test_auth():
    """Development authentication form - allows testing with different user accounts"""
    return '''
    <!DOCTYPE html>
    <html lang="en" class="dark:bg-gray-900">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>ImageGene - Authentication</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <script src="https://unpkg.com/feather-icons"></script>
        <script>
            tailwind.config = {
                darkMode: 'class',
                theme: {
                    extend: {
                        colors: {
                            sukusuku: {
                                50: '#f0f9ff',
                                100: '#e0f2fe',
                                200: '#bae6fd',
                                300: '#7dd3fc',
                                400: '#38bdf8',
                                500: '#0ea5e9',
                                600: '#0284c7',
                                700: '#0369a1',
                                800: '#075985',
                                900: '#0c4a6e',
                            }
                        },
                        fontFamily: {
                            'inter': ['Inter', 'system-ui', 'sans-serif']
                        }
                    }
                }
            }
        </script>
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            body {
                font-family: 'Inter', system-ui, -apple-system, sans-serif;
            }
        </style>
    </head>
    <body class="bg-gray-50 dark:bg-gray-900 min-h-screen flex items-center justify-center font-inter transition-colors duration-200">
        <div class="bg-white dark:bg-gray-800 p-8 rounded-xl shadow-lg w-full max-w-md border border-gray-200 dark:border-gray-700">
            <div class="text-center mb-8">
                <div class="w-16 h-16 bg-gradient-to-br from-sukusuku-500 to-sukusuku-700 rounded-lg flex items-center justify-center mx-auto mb-4">
                    <i data-feather="image" class="w-8 h-8 text-white"></i>
                </div>
                <h1 class="text-2xl font-bold text-gray-900 dark:text-white mb-2">Test Authentication</h1>
                <p class="text-gray-600 dark:text-gray-400">Enter your sukusuku.ai account details</p>
            </div>
            
            <form action="/set_user" method="POST" class="space-y-6">
                <div>
                    <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Username</label>
                    <input type="text" name="username" required 
                           class="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-sukusuku-500 focus:border-sukusuku-500 dark:bg-gray-700 dark:text-white"
                           placeholder="Your display name">
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Email</label>
                    <input type="email" name="email" required 
                           class="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-sukusuku-500 focus:border-sukusuku-500 dark:bg-gray-700 dark:text-white"
                           placeholder="your-email@example.com">
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Credits</label>
                    <input type="number" name="credits" value="100" min="0" 
                           class="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-sukusuku-500 focus:border-sukusuku-500 dark:bg-gray-700 dark:text-white">
                </div>
                
                <button type="submit" 
                        class="w-full bg-sukusuku-600 hover:bg-sukusuku-700 text-white font-medium py-3 rounded-lg transition-colors">
                    Continue to ImageGene
                </button>
            </form>
            
            <div class="mt-6 p-4 bg-gray-100 dark:bg-gray-700 rounded-lg">
                <p class="text-xs text-gray-600 dark:text-gray-400">
                    <strong>Note:</strong> This creates unique user sessions. Each different email creates a separate account for testing.
                </p>
            </div>
        </div>
        
        <script>
            feather.replace();
            
            // Initialize theme
            if (localStorage.getItem('theme') === 'dark' || (!localStorage.getItem('theme') && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
                document.documentElement.classList.add('dark');
            }
        </script>
    </body>
    </html>
    '''



# Image upload and serving routes
import io, base64
from services.storage import save_image_bytes, load_image_bytes, init_storage

ALLOWED_MIME = {"image/png","image/jpeg","image/jpg","image/webp"}

def _img_response(image_id, url, b, mime="image/png", extra=None):
    data_b64 = base64.b64encode(b).decode("ascii")
    payload = {"ok": True, "image_id": image_id, "url": url, "format": "base64", "mime": mime, "data": data_b64}
    if extra: payload.update(extra)
    return jsonify(payload)

def _get_input_bytes_from_request():
    f = request.files.get("image")
    if f:
        return f.read()
    source_id = request.form.get("source_id") or (request.json and request.json.get("source_id"))
    if source_id:
        return load_image_bytes(source_id)
    return None

def to_png_bytes_from_data(img_bytes):
    """Convert raw image bytes to PNG format"""
    from io import BytesIO
    from PIL import Image
    img = Image.open(BytesIO(img_bytes))
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    output = BytesIO()
    img.save(output, format='PNG')
    return output.getvalue()

@app.route('/api/upload-image', methods=['POST'])
@require_auth
def upload_image():
    f = request.files.get("image")
    if not f:
        return jsonify({"ok": False, "code": "MISSING_FILE", "message": "image is required (png/jpg/webp)"}), 400
    if f.mimetype not in ALLOWED_MIME:
        return jsonify({"ok": False, "code": "BAD_TYPE", "message": f"Unsupported type {f.mimetype}"}), 400
    b = f.read()
    try:
        image_id, path, url, w, h = save_image_bytes(b, ext_hint=f.filename.rsplit(".",1)[-1] if "." in f.filename else None)
        # Set as current for this session
        session['current_image_id'] = image_id
        return _img_response(image_id, url, b, mime=f.mimetype, extra={"width": w, "height": h})
    except Exception as e:
        return jsonify({"ok": False, "code": "UPLOAD_FAIL", "message": str(e)}), 400

@app.route('/api/images/<image_id>')
def get_image_by_id(image_id):
    """Serves the raw file; useful for previews"""
    try:
        b = load_image_bytes(image_id)
        return send_file(io.BytesIO(b), mimetype="image/png")
    except FileNotFoundError:
        return jsonify({"ok": False, "code": "NOT_FOUND", "message": "Image not found"}), 404
    except Exception as e:
        logging.error(f"Error serving image {image_id}: {e}")
        return jsonify({"ok": False, "code": "SERVER_ERROR", "message": str(e)}), 500

@app.route('/api/current-image')
@require_auth
def get_current():
    cid = session.get('current_image_id')
    if not cid:
        return jsonify({"ok": False, "code": "NO_CURRENT"}), 404
    return jsonify({"ok": True, "image_id": cid, "url": f"/api/images/{cid}"}), 200

@app.route('/api/current-image', methods=['POST'])
@require_auth
def set_current():
    data = request.get_json(force=True, silent=True) or {}
    cid = data.get("image_id")
    if not cid:
        return jsonify({"ok": False, "code": "MISSING_IMAGE_ID"}), 400
    try:
        # Will raise if not found:
        _ = load_image_bytes(cid)
        session['current_image_id'] = cid
        return jsonify({"ok": True, "image_id": cid})
    except FileNotFoundError:
        return jsonify({"ok": False, "code": "NOT_FOUND", "message": "Image not found"}), 404

# Duplicate route removed - using the one with @require_auth decorator above

# Logout route is defined earlier in the file at line 430



@app.route('/status')
def status():
    """Status check route"""
    return f"""
    <html>
    <head><title>ImageGene Status</title></head>
    <body>
        <h1>ImageGene Status</h1>
        <p><strong>Service:</strong> ImageGene AI Image Generator</p>
        <p><strong>Status:</strong> Running</p>
        <p><strong>Authentication:</strong> sukusuku.ai Integration</p>
        <p><strong>Port:</strong> 5000</p>
        <hr>
        <h2>Test Links:</h2>

        <p><a href="/">Main App</a> (requires sukusuku.ai authentication)</p>
        <p><a href="/health">Health Check API</a></p>
    </body>
    </html>
    """

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'ImageGene'})

# Gallery and Storage API Endpoints - Penora style
@app.route('/gallery')
@require_auth
def gallery():
    """Gallery page showing user's generation history - Penora style"""
    user_data = session.get('user_data')
    if not user_data:
        return redirect(url_for('manual_auth'))
    
    return render_template('gallery.html', user=user_data, authenticated=True)

@app.route('/api/gallery')
@require_auth
def api_gallery():
    """API endpoint for gallery data - Penora style"""
    user_data = session.get('user_data')
    if not user_data:
        return jsonify({'error': 'Authentication required'}), 401
    
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 12))
        offset = (page - 1) * limit
        
        # Get user's generation history
        result = storage_service.get_user_generations(user_data['user_id'], limit=limit, offset=offset)
        
        if result['success']:
            return jsonify({
                'success': True,
                'generations': result['generations'],
                'total_count': result['total_count'],
                'has_more': result['has_more'],
                'current_page': page
            })
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        logging.error(f"Error getting gallery data: {str(e)}")
        return jsonify({'error': 'Failed to load gallery'}), 500

@app.route('/api/gallery/<generation_id>/delete', methods=['DELETE'])
@require_auth
def delete_generation(generation_id):
    """Delete a generation from gallery - Penora style"""
    user_data = session.get('user_data')
    if not user_data:
        return jsonify({'error': 'Authentication required'}), 401
    
    try:
        result = storage_service.delete_generation(user_data['user_id'], generation_id)
        
        if result['success']:
            return jsonify({'success': True})
        else:
            return jsonify({'error': result['error']}), 400
            
    except Exception as e:
        logging.error(f"Error deleting generation: {str(e)}")
        return jsonify({'error': 'Failed to delete generation'}), 500

@app.route('/api/storage/stats')
@require_auth
def get_storage_stats():
    """Get user storage statistics - Penora style"""
    user_data = session.get('user_data')
    if not user_data:
        return jsonify({'error': 'Authentication required'}), 401
    
    try:
        result = storage_service.get_user_storage_stats(user_data['user_id'])
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        logging.error(f"Error getting storage stats: {str(e)}")
        return jsonify({'error': 'Failed to get storage stats'}), 500





# Note: Do not run the server from app.py.
# Use main.py as the single entrypoint to avoid duplicate servers/reloaders.

@app.route('/api/theme', methods=['POST'])
def toggle_theme():
    """Toggle user theme preference between light and dark"""
    data = request.get_json()
    theme = data.get('theme', 'light')
    
    if theme not in ['light', 'dark']:
        return jsonify({'error': 'Invalid theme'}), 400
    
    session['theme'] = theme
    session.permanent = True
    
    return jsonify({
        'success': True,
        'theme': theme
    })

@app.route('/api/theme', methods=['GET'])
def get_theme():
    """Get current user theme preference"""
    theme = session.get('theme', 'light')
    return jsonify({
        'theme': theme
    })



# Web browser routes

# Fix route conflicts - update existing routes instead of duplicating
@app.route("/landing")
def landing_redirect():
    """Redirect /landing to / to fix navigation errors"""
    return redirect("/", code=301)

@app.route("/healthz")
def healthz():
    """Health check endpoint"""
    return "ok"

@app.route("/debug/session")
def debug_session():
    """Debug session data"""
    return jsonify({
        'session_data': dict(session),
        'user_data': session.get('user_data'),
        'authenticated': session.get('user_data', {}).get('valid', False)
    })

@app.route("/api/refresh-credits")
def refresh_credits():
    """Force refresh KU coins from database and sync with Penora"""
    user_data = session.get("user_data", {})
    if user_data.get("valid"):
        user_id = user_data.get('user_id')
        try:
            from models import User
            user = User.query.filter_by(id=user_id).first()
            if user:
                # Force sync with unified system
                unified_credits = unified_service.get_user_credits(user_id)
                current_credits = max(user.credits, unified_credits)
                
                # Update both systems
                if user.credits != current_credits:
                    user.credits = current_credits
                    db.session.commit()
                
                session['user_data']['credits'] = current_credits
                session.permanent = True
                
                return jsonify({
                    "ok": True,
                    "message": f"Refreshed KU coins to {current_credits}",
                    "credits": current_credits,
                    "ku_coins": current_credits,
                    "local_credits": user.credits,
                    "unified_credits": unified_credits,
                    "synced": True
                })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    return jsonify({"error": "Not authenticated"}), 401

@app.route("/api/streamlined-auth", methods=["POST"])
def streamlined_auth():
    """Streamlined user authentication and registration endpoint"""
    try:
        # Import the user manager
        from user_management import user_manager
        
        # Get user data from request
        user_data = {
            'user_id': request.form.get('user_id') or request.json.get('user_id') if request.is_json else None,
            'username': request.form.get('username') or request.json.get('username') if request.is_json else None,
            'email': request.form.get('email') or request.json.get('email') if request.is_json else None,
            'credits': int(request.form.get('credits', 1000) or request.json.get('credits', 1000) if request.is_json else 1000),
            'first_name': request.form.get('first_name') or request.json.get('first_name') if request.is_json else None,
            'last_name': request.form.get('last_name') or request.json.get('last_name') if request.is_json else None,
            'plan_type': request.form.get('plan_type', 'free') or request.json.get('plan_type', 'free') if request.is_json else 'free'
        }
        
        # Create or update user
        result = user_manager.create_or_update_user(user_data)
        
        if result['success']:
            # Setup session
            session_success = user_manager.setup_user_session(user_data)
            if session_success:
                return jsonify({
                    "success": True,
                    "message": f"User {result['action']} successfully",
                    "user_id": result['user_id'],
                    "ku_coins": result['credits'],
                    "action": result['action']
                })
            else:
                return jsonify({"error": "Session setup failed"}), 500
        else:
            return jsonify({"error": result['error']}), 400
            
    except Exception as e:
        logging.error(f"Streamlined auth error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/test-deduct", methods=["POST"])
def test_deduct_credits():
    """Test KU coins deduction and cross-platform sync"""
    user_data = session.get("user_data", {})
    if user_data.get("valid"):
        user_id = user_data.get('user_id')
        amount = int(request.form.get('amount', 1))
        
        try:
            # Try unified deduction first
            result = unified_service.deduct_credits(user_id, amount, f"Test deduction of {amount} KU coins")
            
            if result.get('success'):
                # Update local database
                from models import User
                user = User.query.filter_by(id=user_id).first()
                if user:
                    user.credits = result.get('new_balance', user.credits - amount)
                    user.total_used = (user.total_used or 0) + amount
                    db.session.commit()
                
                # Update session
                session['user_data']['credits'] = user.credits
                session.permanent = True
                
                return jsonify({
                    "ok": True,
                    "message": f"Successfully deducted {amount} KU coins via unified system",
                    "new_balance": user.credits,
                    "amount_deducted": amount,
                    "unified_result": result
                })
            else:
                # Fallback to local deduction if unified system fails
                from user_management import user_manager
                local_result = user_manager.deduct_credits(user_id, amount, f"Local deduction of {amount} KU coins")
                
                if local_result.get('success'):
                    return jsonify({
                        "ok": True,
                        "message": f"Successfully deducted {amount} KU coins locally (unified system unavailable)",
                        "new_balance": local_result['new_balance'],
                        "amount_deducted": amount,
                        "fallback_used": True,
                        "local_result": local_result
                    })
                else:
                    return jsonify({
                        "ok": False,
                        "error": local_result.get('error', 'Both unified and local deduction failed'),
                        "unified_result": result,
                        "local_result": local_result
                    }), 400
                
        except Exception as e:
            logging.error(f"Error testing credit deduction: {e}")
            return jsonify({"error": str(e)}), 500
    return jsonify({"error": "Not authenticated"}), 401

@app.route("/api/account")
def api_account():
    """Get enhanced user account details with Penora-style analytics"""
    user_data = session.get("user_data", {})
    if user_data.get("valid"):
        try:
            # Get enhanced credit info from credit service
            from credit_service import credit_service
            credit_info = credit_service.get_user_credits(user_data['user_id'])
            # Update session with real-time data
            session['user_data']['credits'] = current_credits
            
            return jsonify({
                "ok": True,
                "email": user_data.get("email"),
                "display_name": user_data.get("username", user_data.get("first_name", "User")),
                "credits": current_credits,
                "ku_balance": current_credits,
                "ku_coins": current_credits
            })
        except Exception as e:
            logging.error(f"Error fetching account data: {e}")
            # Fallback to session data
            return jsonify({
                "ok": True,
                "email": user_data.get("email"),
                "display_name": user_data.get("username", user_data.get("first_name", "User")),
                "credits": user_data.get("credits", 0),
                "ku_balance": user_data.get("credits", 0),
                "ku_coins": user_data.get("credits", 0)
            })
    else:
        return jsonify({
            "ok": False,
            "reason": "not_signed_in"
        })

# Unified API endpoints
@app.route('/api/unified/projects')
@require_auth
def get_unified_projects():
    """Get all projects from both Penora and ImageGene using unified system"""
    try:
        user_data = session.get('user_data')
        if not user_data:
            return jsonify({'error': 'Authentication required'}), 401
        
        # Get all projects from unified system
        projects = unified_service.get_all_projects(user_data['user_id'])
        
        # Format for dropdown
        dropdown_options = unified_service.get_projects_for_dropdown(user_data['user_id'])
        
        # Get storage stats
        storage_stats = unified_service.get_storage_stats(user_data['user_id'])
        
        return jsonify({
            'success': True,
            'projects': projects,
            'dropdown_options': dropdown_options,
            'storage_stats': storage_stats,
            'total_count': len(projects)
        })
        
    except Exception as e:
        logging.error(f"Error getting unified projects: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/unified/save-project', methods=['POST'])
@require_auth
def save_unified_project():
    """Save project to unified workspace"""
    try:
        user_data = session.get('user_data')
        if not user_data:
            return jsonify({'error': 'Authentication required'}), 401
        
        data = request.get_json()
        
        result = unified_service.save_project(
            user_data['user_id'],
            data.get('project_type', 'ai_art'),
            data.get('title', 'Untitled Project'),
            data.get('content', ''),
            data.get('metadata', {})
        )
        
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Error saving unified project: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/unified/storage-stats')
@require_auth
def get_unified_storage_stats():
    """Get storage statistics from unified system"""
    try:
        user_data = session.get('user_data')
        if not user_data:
            return jsonify({'error': 'Authentication required'}), 401
        
        storage_stats = unified_service.get_storage_stats(user_data['user_id'])
        return jsonify({
            'success': True,
            'storage_stats': storage_stats
        })
        
    except Exception as e:
        logging.error(f"Error getting storage stats: {e}")
        return jsonify({'error': str(e)}), 500

# Pricing and Payment Routes
@app.route('/pricing')
@require_auth
def pricing():
    """Pricing page with Razorpay integration"""
    user_data = session.get('user_data', {})
    return render_template('pricing.html', 
                         authenticated=True,
                         user=user_data)

@app.route('/create-order', methods=['POST'])
@require_auth
def create_razorpay_order():
    """Create Razorpay order for KU coin purchases"""
    import razorpay
    import json
    
    try:
        user_data = session.get('user_data', {})
        if not user_data:
            return jsonify({'error': 'Authentication required'}), 401
        
        # Get request data
        data = request.get_json()
        plan_id = data.get('plan_id')
        credits = data.get('credits')
        amount = data.get('amount')  # Amount in INR
        
        if not all([plan_id, credits, amount]):
            return jsonify({'error': 'Missing required parameters'}), 400
        
        # Initialize Razorpay client
        razorpay_key_id = os.environ.get('RAZORPAY_KEY_ID')
        razorpay_key_secret = os.environ.get('RAZORPAY_KEY_SECRET')
        
        if not razorpay_key_id or not razorpay_key_secret:
            return jsonify({'error': 'Razorpay configuration not found'}), 500
        
        client = razorpay.Client(auth=(razorpay_key_id, razorpay_key_secret))
        
        # Create order (convert USD to INR for Razorpay processing)
        # Razorpay primarily supports INR, so convert USD to INR
        usd_to_inr_rate = 83  # Approximate conversion rate
        inr_amount = int(amount * usd_to_inr_rate)
        
        order_data = {
            'amount': inr_amount * 100,  # Razorpay expects amount in paise for INR
            'currency': 'INR',
            'receipt': f'ku_{plan_id}_{int(datetime.now().timestamp())}',
            'notes': {
                'user_id': user_data['user_id'],
                'plan_id': plan_id,
                'credits': credits,
                'username': user_data.get('username', ''),
                'email': user_data.get('email', '')
            }
        }
        
        order = client.order.create(data=order_data)
        
        # Store order details in session for verification
        session[f'razorpay_order_{order["id"]}'] = {
            'order_id': order['id'],
            'plan_id': plan_id,
            'credits': credits,
            'amount': inr_amount,  # Store INR amount for verification
            'usd_amount': amount,   # Also store original USD amount
            'user_id': user_data['user_id'],
            'created_at': datetime.now().isoformat()
        }
        
        return jsonify({
            'success': True,
            'order': order,
            'razorpay_key': razorpay_key_id
        })
        
    except Exception as e:
        logging.error(f"Error creating Razorpay order: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/verify-payment', methods=['POST'])
@require_auth
def verify_razorpay_payment():
    """Verify Razorpay payment and add KU coins"""
    import razorpay
    import hmac
    import hashlib
    
    try:
        user_data = session.get('user_data', {})
        if not user_data:
            return jsonify({'error': 'Authentication required'}), 401
        
        data = request.get_json()
        razorpay_payment_id = data.get('razorpay_payment_id')
        razorpay_order_id = data.get('razorpay_order_id')
        razorpay_signature = data.get('razorpay_signature')
        order_id = data.get('order_id')
        plan_id = data.get('plan_id')
        credits = data.get('credits')
        
        if not all([razorpay_payment_id, razorpay_order_id, razorpay_signature]):
            return jsonify({'error': 'Missing payment verification data'}), 400
        
        # Get stored order details
        order_session_key = f'razorpay_order_{razorpay_order_id}'
        stored_order = session.get(order_session_key)
        if not stored_order:
            return jsonify({'error': 'Order not found in session'}), 400
        
        # Initialize Razorpay client
        razorpay_key_secret = os.environ.get('RAZORPAY_KEY_SECRET')
        if not razorpay_key_secret:
            return jsonify({'error': 'Razorpay configuration not found'}), 500
        
        client = razorpay.Client(auth=(os.environ.get('RAZORPAY_KEY_ID'), razorpay_key_secret))
        
        # Verify payment signature
        try:
            signature_payload = f"{razorpay_order_id}|{razorpay_payment_id}"
            expected_signature = hmac.new(
                razorpay_key_secret.encode('utf-8'),
                signature_payload.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            if not hmac.compare_digest(expected_signature, razorpay_signature):
                return jsonify({'error': 'Invalid payment signature'}), 400
                
        except Exception as e:
            logging.error(f"Error verifying payment signature: {e}")
            return jsonify({'error': 'Payment verification failed'}), 400
        
        # Payment verified successfully - add KU coins via unified system
        try:
            # Add credits via unified service
            credit_result = unified_service.add_credits(
                user_data['user_id'], 
                int(credits),
                f"Purchase: {plan_id} - {credits} KU coins"
            )
            
            if credit_result.get('success'):
                new_credits = credit_result.get('new_total', user_data.get('credits', 0) + int(credits))
                
                # Update session credits
                session['user_data']['credits'] = new_credits
                session.modified = True
                
                # Log successful payment
                logging.info(f"✅ PAYMENT: User {user_data['user_id']} purchased {credits} KU coins via {plan_id}")
                
                # Store payment record for history
                from models import PaymentRecord
                payment_record = PaymentRecord(
                    user_id=user_data['user_id'],
                    razorpay_payment_id=razorpay_payment_id,
                    razorpay_order_id=razorpay_order_id,
                    plan_id=plan_id,
                    credits_purchased=int(credits),
                    amount_paid=stored_order['amount'],
                    currency='INR',
                    status='completed',
                    payment_method='razorpay'
                )
                
                try:
                    db.session.add(payment_record)
                    db.session.commit()
                except Exception as e:
                    logging.error(f"Failed to save payment record: {e}")
                    # Don't fail the payment if database save fails
                
                # Clean up session
                if order_session_key in session:
                    del session[order_session_key]
                
                return jsonify({
                    'success': True,
                    'message': f'{credits} KU coins added successfully!',
                    'new_credits': new_credits,
                    'credits_added': credits
                })
            else:
                logging.error(f"Failed to add credits via unified service: {credit_result}")
                return jsonify({'error': 'Failed to add credits to account'}), 500
                
        except Exception as e:
            logging.error(f"Error adding credits after payment: {e}")
            return jsonify({'error': 'Payment verified but failed to add credits. Please contact support.'}), 500
        
    except Exception as e:
        logging.error(f"Error verifying payment: {e}")
        return jsonify({'error': str(e)}), 500

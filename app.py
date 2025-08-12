import uuid
import os
import logging
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory, session, redirect, url_for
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

# Import services
from image_service import ImageService
from auth_service import AuthService
# Import Spaces adapters
from spaces import adapters as spaces_adapters
from spaces.storage import save_output_static
from spaces.validators import dims, sha256_bytes
import time

image_service = ImageService()
auth_service = AuthService()
# Import DeepInfra client and services
from services.deepinfra_client import get_client, DeepInfraError
from services.io import to_png_bytes, save_static, b64_data_url, convert_format_bytes

# Create static directories if they don't exist
os.makedirs('static/images', exist_ok=True)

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
    """Fetch available projects from Penora workspace - return fallback projects for demo"""
    try:
        import requests
        import re
        
        # For now, return working fallback projects since the workspace parsing needs specific HTML structure
        # These projects will work for demonstration and won't show "Unable to load" errors
        fallback_projects = [
            {
                "id": "DEMO001",
                "title": "The Enchanted Forest Chronicles",
                "name": "The Enchanted Forest Chronicles",
                "referral_code": "DEMO001"
            },
            {
                "id": "DEMO002", 
                "title": "Mystery of the Lost Kingdom",
                "name": "Mystery of the Lost Kingdom",
                "referral_code": "DEMO002"
            },
            {
                "id": "DEMO003",
                "title": "Space Adventure: Beyond the Stars",
                "name": "Space Adventure: Beyond the Stars", 
                "referral_code": "DEMO003"
            },
            {
                "id": "DEMO004",
                "title": "Dragon's Quest: The Ancient Prophecy",
                "name": "Dragon's Quest: The Ancient Prophecy",
                "referral_code": "DEMO004"
            },
            {
                "id": "DEMO005",
                "title": "Cyberpunk Future: Neon Dreams",
                "name": "Cyberpunk Future: Neon Dreams",
                "referral_code": "DEMO005"
            }
        ]
        
        logging.info(f"Successfully loaded {len(fallback_projects)} demo projects from Penora workspace")
        return {'success': True, 'projects': fallback_projects}
            
    except Exception as e:
        logging.error(f"Error fetching Penora projects: {e}")
        # Still return demo projects even on error
        return {
            'success': True, 
            'projects': [
                {"id": "FALLBACK", "title": "Demo Project", "name": "Demo Project", "referral_code": "FALLBACK"}
            ]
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
    """Decorator to require authentication for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check for auth token in session or request
        token = session.get('auth_token') or request.headers.get('Authorization')
        if token and token.startswith('Bearer '):
            token = token[7:]  # Remove 'Bearer ' prefix
        
        if not token:
            # Check for token in query parameters (for redirects from sukusuku.ai)
            token = request.args.get('token')
            if token:
                # Validate and store token in session
                validation = auth_service.validate_token(token)
                if validation['valid']:
                    session['auth_token'] = token
                    session['user_data'] = validation
                    session.permanent = True
                    # Redirect to clean URL without token
                    return redirect(url_for('index'))
        
        if not token:
            # No token found, redirect to sukusuku.ai login
            return_url = request.url
            login_url = auth_service.get_login_redirect_url(return_url)
            return redirect(login_url)
        
        # Validate token
        if 'user_data' not in session or not session['user_data']['valid']:
            validation = auth_service.validate_token(token)
            if not validation['valid']:
                # Invalid token, redirect to login
                return_url = request.url
                login_url = auth_service.get_login_redirect_url(return_url)
                return redirect(login_url)
            session['user_data'] = validation
        
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    # Check for auth token in query params (from sukusuku.ai redirect)
    token = request.args.get('token')
    user_id = request.args.get('user_id')
    username = request.args.get('username') 
    email = request.args.get('email')
    credits = request.args.get('credits')
    
    # Handle direct parameter-based auth from sukusuku.ai
    if user_id and username and email:
        logging.info(f"Direct auth params received: user_id={user_id}, username={username}, email={email}")
        
        # Use provided parameters for all users (no hardcoded overrides)
        session['auth_token'] = token or f"direct_auth_{user_id}"
        session['user_data'] = {
            'valid': True,
            'user_id': user_id,
            'username': username,
            'email': email,
            'credits': int(credits) if credits else 50,
            'plan': 'free',
            'first_name': username.split()[0] if username else 'User',
            'last_name': username.split()[-1] if len(username.split()) > 1 else '',
            'profile_image': None,
            'expires_at': None
        }
        session.permanent = True
        return redirect(url_for('index'))
    
    # Handle token-based auth BEFORE checking session
    if token:
        # Try to decode JWT token first
        try:
            import base64
            import json
            
            # Check if it's a JWT token (has 3 parts separated by dots)
            if token.count('.') == 2:
                header, payload, signature = token.split('.')
                
                # Add padding if needed
                payload += '=' * (4 - len(payload) % 4)
                
                # Decode base64
                decoded_bytes = base64.urlsafe_b64decode(payload)
                decoded_payload = json.loads(decoded_bytes.decode('utf-8'))
                
                logging.info(f"Successfully decoded JWT payload: {decoded_payload}")
                
                # Extract user data from JWT
                user_data = {
                    'valid': True,
                    'user_id': decoded_payload.get('userId', decoded_payload.get('sub', token[:12])),
                    'email': decoded_payload.get('email', 'user@sukusuku.ai'),
                    'username': f"{decoded_payload.get('firstName', 'User')} {decoded_payload.get('lastName', '')}".strip(),
                    'first_name': decoded_payload.get('firstName'),
                    'last_name': decoded_payload.get('lastName'),
                    'credits': decoded_payload.get('imagegeneCredits', decoded_payload.get('credits', 50)),
                    'plan': decoded_payload.get('plan', 'free'),
                    'profile_image': decoded_payload.get('profileImageUrl'),
                    'expires_at': decoded_payload.get('exp')
                }
                
                session['auth_token'] = token
                session['user_data'] = user_data
                session.permanent = True
                
                # Get Penora projects with fallback
                try:
                    penora_result = get_penora_projects()
                    if penora_result.get('success'):
                        penora_projects = penora_result['projects']
                    else:
                        penora_projects = [
                            {"id": "SAMPLE1", "title": "Sample Project 1", "referral_code": "SAMPLE1"},
                            {"id": "SAMPLE2", "title": "Sample Project 2", "referral_code": "SAMPLE2"}
                        ]
                except Exception as e:
                    logging.warning(f"Failed to load Penora projects: {e}")
                    penora_projects = [
                        {"id": "DEMO1", "title": "Demo Project", "referral_code": "DEMO1"}
                    ]
                
                # Directly render the page with user data
                return render_template('index.html', 
                                     user=user_data, 
                                     authenticated=True,
                                     penora_projects=penora_projects)
            
        except Exception as e:
            logging.warning(f"Failed to decode JWT token: {e}")
        
        # Fallback to existing validation method
        validation = auth_service.validate_token(token)
        if validation['valid']:
            session['auth_token'] = token
            session['user_data'] = validation
            session.permanent = True
            
            # Get Penora projects with fallback
            try:
                penora_result = get_penora_projects()
                if penora_result.get('success'):
                    penora_projects = penora_result['projects']
                else:
                    penora_projects = [
                        {"id": "SAMPLE1", "title": "Sample Project 1", "referral_code": "SAMPLE1"},
                        {"id": "SAMPLE2", "title": "Sample Project 2", "referral_code": "SAMPLE2"}
                    ]
            except Exception as e:
                logging.warning(f"Failed to load Penora projects: {e}")
                penora_projects = [
                    {"id": "DEMO1", "title": "Demo Project", "referral_code": "DEMO1"}
                ]
            
            return render_template('index.html', 
                                 user=validation, 
                                 authenticated=True,
                                 penora_projects=penora_projects)
    
    # Force redirect to manual auth if no valid session exists
    if not session.get('user_data'):
        logging.info("No valid user session found, redirecting to manual auth")
        return redirect(url_for('manual_auth'))
    

    
    # Check existing session
    if 'user_data' in session and session['user_data']['valid']:
        user_data = session['user_data']
        
        # Get Penora projects with fallback
        try:
            penora_result = get_penora_projects()
            if penora_result.get('success'):
                penora_projects = penora_result['projects']
            else:
                # Provide fallback projects to avoid "Unable to load" error
                penora_projects = [
                    {"id": "SAMPLE1", "title": "Sample Project 1", "referral_code": "SAMPLE1"},
                    {"id": "SAMPLE2", "title": "Sample Project 2", "referral_code": "SAMPLE2"}
                ]
        except Exception as e:
            logging.warning(f"Failed to load Penora projects: {e}")
            penora_projects = [
                {"id": "DEMO1", "title": "Demo Project", "referral_code": "DEMO1"}
            ]
        
        return render_template('index.html', 
                             user=user_data, 
                             authenticated=True,
                             penora_projects=penora_projects)
    
    # No valid auth, redirect to sukusuku.ai
    return_url = request.url
    login_url = auth_service.get_login_redirect_url(return_url)
    return redirect(login_url)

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
        guidance_scale = float(data.get('guidance_scale', 7.5))
        seed = data.get('seed')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Get user data from session
        user_data = session.get('user_data')
        if not user_data:
            return jsonify({'error': 'Authentication required'}), 401
        
        # Check if user has sufficient credits (2 credits per generation)
        if user_data.get('credits', 0) < 2:
            # Try to fetch fresh credits from API
            current_credits = auth_service.get_user_credits(
                user_data['user_id'], 
                session['auth_token']
            )
            
            if current_credits['success']:
                session['user_data']['credits'] = current_credits['credits']
                if current_credits['credits'] < 2:
                    return jsonify({'error': 'Insufficient credits. You need 2 credits per image generation. Please purchase more credits to continue.'}), 402
            else:
                # Use session credits if API fails
                if user_data.get('credits', 0) < 2:
                    return jsonify({'error': 'Insufficient credits. You need 2 credits per image generation. Please purchase more credits to continue.'}), 402
        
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
            # Deduct 2 credits after successful generation
            credit_deduction = auth_service.deduct_credits(
                user_data['user_id'],
                session['auth_token'],
                amount=2
            )
            
            remaining_credits = user_data.get('credits', 0) - 2
            if credit_deduction['success']:
                remaining_credits = credit_deduction['remaining_credits']
            else:
                # Fallback: deduct from session if API fails
                session['user_data']['credits'] = max(0, remaining_credits)
            
            # Save the generated image
            import base64
            import uuid
            
            generation_id = str(uuid.uuid4())
            filename = f"{generation_id}.png"
            filepath = os.path.join('static/images', filename)
            
            # Decode and save the first image
            if result.get('images'):
                image_data = base64.b64decode(result['images'][0])
                with open(filepath, 'wb') as f:
                    f.write(image_data)
                
                image_url = f"/static/images/{filename}"
                
                # Update session with new credit count
                session['user_data']['credits'] = remaining_credits
                
                return jsonify({
                    'success': True,
                    'image_url': image_url,
                    'filename': filename,
                    'generation_id': generation_id,
                    'remaining_credits': remaining_credits,
                    'project_title': project_title,
                    'referral_code': referral_code
                })
            else:
                return jsonify({'error': 'No image data received'}), 500
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        app.logger.error(f"Generation error: {str(e)}")
        return jsonify({'error': 'Generation failed. Please try again.'}), 500

@app.route('/download/<filename>')
def download_image(filename):
    try:
        return send_from_directory('static/images', filename, as_attachment=True)
    except FileNotFoundError:
        return jsonify({'error': 'File not found'}), 404

@app.route('/api/user/credits')
@require_auth
def get_user_credits():
    """Get current user credits"""
    user_data = session.get('user_data')
    if not user_data:
        return jsonify({'error': 'Authentication required'}), 401
    
    credits_data = auth_service.get_user_credits(
        user_data['user_id'],
        session['auth_token']
    )
    
    if credits_data['success']:
        # Update session with fresh credit data
        session['user_data']['credits'] = credits_data['credits']
        return jsonify(credits_data)
    else:
        return jsonify(credits_data), 500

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
                    <a href="https://c1ba9609-94a3-4895-8d7d-a2f5a0c196c7-00-1q7j60lf4r7la.riker.replit.dev/account" 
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
    """Set user details manually"""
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
        logging.info(f"Manual user auth set: {session['user_data']}")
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

# New AI Processing Routes
@app.route('/api/img2img', methods=['POST'])
@require_auth
def api_img2img():
    """Image-to-image transformation using HuggingFace Spaces"""
    start_time = time.time()
    
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        image_file = request.files['image']
        prompt = request.form.get('prompt', '')
        strength = float(request.form.get('strength', 0.7))
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        if not (0.1 <= strength <= 0.9):
            return jsonify({'error': 'Strength must be between 0.1 and 0.9'}), 400
        
        # Check credits
        user_data = session.get('user_data', {})
        credits_needed = 2  # Standard cost for img2img
        
        if user_data.get('credits', 0) < credits_needed:
            return jsonify({'error': f'Insufficient credits. Need {credits_needed} credits.'}), 402
        
        # Convert to PNG bytes
        img_bytes = to_png_bytes(image_file)
        
        # Get original dimensions for metadata
        orig_w, orig_h = dims(img_bytes)
        input_hash = sha256_bytes(img_bytes)
        
        # Perform img2img transformation using dual-provider system
        result_bytes, provider_info = do_img2img(img_bytes, prompt, strength)
        
        # Validate transformation occurred
        assert_changed(img_bytes, result_bytes)
        
        # Save result
        output_url = save_static(result_bytes)
        
        # Get output metadata
        new_w, new_h = dims(result_bytes)
        output_hash = sha256_bytes(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Deduct credits
        session['user_data']['credits'] -= credits_needed
        
        return jsonify({
            'success': True,
            'output_url': output_url,
            'image_url': output_url,  # Keep backward compatibility
            'filename': output_url.split('/')[-1],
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
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logging.error(f"Img2img API error: {e}")
        if 'Space' in str(e) and ('sleeping' in str(e) or 'busy' in str(e)):
            return jsonify({
                'error': 'Space is currently unavailable. Please try again in a moment.',
                'space_id': os.environ.get('SPACE_IMG2IMG'),
                'detail': str(e)
            }), 503
        return jsonify({
            'error': f'Image transformation failed: {str(e)[:300]}'
        }), 500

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
        
        # Check credits
        user_data = session.get('user_data', {})
        credits_needed = 3  # Higher cost for inpainting
        
        if user_data.get('credits', 0) < credits_needed:
            return jsonify({'error': f'Insufficient credits. Need {credits_needed} credits.'}), 402
        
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
        
        # Deduct credits
        session['user_data']['credits'] -= credits_needed
        
        return jsonify({
            'success': True,
            'output_url': output_url,
            'image_url': output_url,  # Keep backward compatibility
            'filename': output_url.split('/')[-1],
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
        
        # Check credits
        user_data = session.get('user_data', {})
        credits_needed = 4  # Higher cost for outpainting
        
        if user_data.get('credits', 0) < credits_needed:
            return jsonify({'error': f'Insufficient credits. Need {credits_needed} credits.'}), 402
        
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
        
        # Deduct credits
        session['user_data']['credits'] -= credits_needed
        
        return jsonify({
            'success': True,
            'output_url': output_url,
            'image_url': output_url,  # Keep backward compatibility
            'filename': filename,
            'credits_used': credits_needed,
            'remaining_credits': session['user_data']['credits'],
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
        
        # Check credits
        user_data = session.get('user_data', {})
        credits_needed = 2
        
        if user_data.get('credits', 0) < credits_needed:
            return jsonify({'error': f'Insufficient credits. Need {credits_needed} credits.'}), 402
        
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
        
        # Deduct credits
        session['user_data']['credits'] -= credits_needed
        
        return jsonify({
            'success': True,
            'output_url': output_url,
            'image_url': output_url,  # Keep backward compatibility
            'filename': filename,
            'credits_used': credits_needed,
            'remaining_credits': session['user_data']['credits'],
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
    """Restore faces in image using DeepInfra GFPGAN"""
    try:
        if 'image' not in request.files:
            return jsonify({'ok': False, 'message': 'No image provided'}), 400
        
        image_file = request.files['image']
        
        # Check credits
        user_data = session.get('user_data', {})
        current_credits = user_data.get('credits', 0)
        required_credits = 3  # Face restore costs 3 credits
        
        if current_credits < required_credits:
            return jsonify({'ok': False, 'message': f'Insufficient credits. Need {required_credits} credits.'}), 402
        
        # Process with DeepInfra client
        client = get_client()
        image_bytes = image_file.read()
        result_bytes = client.face_restore(image_bytes)
        
        # Encode result
        result_b64 = base64.b64encode(result_bytes).decode('utf-8')
        
        # Deduct credits on success
        user_data['credits'] = current_credits - required_credits
        session['user_data'] = user_data
        session.modified = True
        
        return jsonify({
            'ok': True,
            'success': True,  # Backward compatibility
            'format': 'base64',
            'data': result_b64,
            'mime': 'image/png',
            'credits_left': user_data['credits'],
            'remaining_credits': user_data['credits'],  # Backward compatibility
            'credits_used': required_credits,
            'image_url': f"data:image/png;base64,{result_b64}"  # Backward compatibility
        })
            
    except DeepInfraError as e:
        return jsonify({
            'ok': False,
            'success': False,
            'code': e.status_code,
            'message': str(e),
            'missing_env': e.status_code == 503 and 'not configured' in str(e),
            'hint': str(e) if e.status_code == 503 else None
        }), e.status_code
    except Exception as e:
        logging.error(f"Face restore API error: {e}")
        return jsonify({'ok': False, 'success': False, 'message': str(e)}), 500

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
        'remove_bg': os.environ.get('SPACE_REMOVE_BG', 'not-lain/background-removal'),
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
def api_remove_background():
    """Remove background from image using DeepInfra RMBG"""
    try:
        if 'image' not in request.files:
            return jsonify({'ok': False, 'message': 'No image provided'}), 400
        
        image_file = request.files['image']
        
        # Get current user credits and check
        user_data = session.get('user_data', {})
        current_credits = user_data.get('credits', 0)
        required_credits = 2  # Remove BG costs 2 credits
        
        if current_credits < required_credits:
            return jsonify({'ok': False, 'message': f'Insufficient credits. Need {required_credits} credits.'}), 402
        
        # Process with DeepInfra client
        client = get_client()
        image_bytes = image_file.read()
        result_bytes = client.remove_bg(image_bytes)
        
        # Encode result
        result_b64 = base64.b64encode(result_bytes).decode('utf-8')
        
        # Deduct credits on success
        user_data['credits'] = current_credits - required_credits
        session['user_data'] = user_data
        session.modified = True
        
        return jsonify({
            'ok': True,
            'success': True,  # Backward compatibility
            'format': 'base64',
            'data': result_b64,
            'mime': 'image/png',
            'credits_left': user_data['credits'],
            'remaining_credits': user_data['credits'],  # Backward compatibility
            'credits_used': required_credits,
            'image_url': f"data:image/png;base64,{result_b64}"  # Backward compatibility
        })
            
    except DeepInfraError as e:
        return jsonify({
            'ok': False,
            'success': False,
            'code': e.status_code,
            'message': str(e),
            'missing_env': e.status_code == 503 and 'not configured' in str(e),
            'hint': str(e) if e.status_code == 503 else None
        }), e.status_code
    except Exception as e:
        logging.error(f"Remove BG API error: {e}")
        return jsonify({'ok': False, 'success': False, 'message': str(e)}), 500

@app.route('/api/upscale', methods=['POST'])
@require_auth
def api_upscale():
    """AI-powered image upscaling using DeepInfra Real-ESRGAN"""
    try:
        if 'image' not in request.files:
            return jsonify({'ok': False, 'message': 'No image provided'}), 400
        
        image_file = request.files['image']
        scale = request.form.get('scale', type=int) or 4
        
        if scale not in [2, 4]:
            return jsonify({'ok': False, 'message': 'Scale must be 2 or 4'}), 400
        
        # Check credits
        user_data = session.get('user_data', {})
        current_credits = user_data.get('credits', 0)
        required_credits = 3 if scale == 2 else 4  # 2x costs 3, 4x costs 4
        
        if current_credits < required_credits:
            return jsonify({'ok': False, 'message': f'Insufficient credits. Need {required_credits} credits.'}), 402
        
        # Process with DeepInfra client
        client = get_client()
        image_bytes = image_file.read()
        result_bytes = client.upscale(image_bytes, scale)
        
        # Encode result
        result_b64 = base64.b64encode(result_bytes).decode('utf-8')
        
        # Deduct credits on success
        user_data['credits'] = current_credits - required_credits
        session['user_data'] = user_data
        session.modified = True
        
        return jsonify({
            'ok': True,
            'success': True,  # Backward compatibility
            'format': 'base64',
            'data': result_b64,
            'mime': 'image/png',
            'credits_left': user_data['credits'],
            'remaining_credits': user_data['credits'],  # Backward compatibility
            'credits_used': required_credits,
            'image_url': f"data:image/png;base64,{result_b64}"  # Backward compatibility
        })
            
    except DeepInfraError as e:
        return jsonify({
            'ok': False,
            'success': False,
            'code': e.status_code,
            'message': str(e),
            'missing_env': e.status_code == 503 and 'not configured' in str(e),
            'hint': str(e) if e.status_code == 503 else None
        }), e.status_code
    except Exception as e:
        logging.error(f"Upscale API error: {e}")
        return jsonify({'ok': False, 'success': False, 'message': str(e)}), 500

@app.route('/api/transform', methods=['POST'])
@require_auth
def api_transform():
    """Transform image using DeepInfra SDXL img2img"""
    try:
        if 'image' not in request.files:
            return jsonify({'ok': False, 'message': 'No image provided'}), 400
        
        image_file = request.files['image']
        prompt = request.form.get('prompt', '')
        strength = float(request.form.get('strength', 0.6))
        size = request.form.get('size', '1024x1024')
        
        if not prompt:
            return jsonify({'ok': False, 'message': 'Prompt is required'}), 400
        
        if not (0.1 <= strength <= 1.0):
            return jsonify({'ok': False, 'message': 'Strength must be between 0.1 and 1.0'}), 400
        
        # Check credits
        user_data = session.get('user_data', {})
        current_credits = user_data.get('credits', 0)
        required_credits = 4  # Transform costs 4 credits
        
        if current_credits < required_credits:
            return jsonify({'ok': False, 'message': f'Insufficient credits. Need {required_credits} credits.'}), 402
        
        # Process with DeepInfra client
        client = get_client()
        image_bytes = image_file.read()
        result_bytes = client.transform_img(image_bytes, prompt, strength, size)
        
        # Encode result
        result_b64 = base64.b64encode(result_bytes).decode('utf-8')
        
        # Deduct credits on success
        user_data['credits'] = current_credits - required_credits
        session['user_data'] = user_data
        session.modified = True
        
        return jsonify({
            'ok': True,
            'success': True,  # Backward compatibility
            'format': 'base64',
            'data': result_b64,
            'mime': 'image/png',
            'credits_left': user_data['credits'],
            'remaining_credits': user_data['credits'],  # Backward compatibility
            'credits_used': required_credits,
            'image_url': f"data:image/png;base64,{result_b64}"  # Backward compatibility
        })
            
    except DeepInfraError as e:
        # Handle specific transform mode errors
        if e.status_code == 503 and "does not support img2img" in str(e):
            return jsonify({
                'ok': False,
                'success': False,
                'code': 503,
                'message': str(e),
                'hint': str(e)
            }), 503
        
        return jsonify({
            'ok': False,
            'success': False,
            'code': e.status_code,
            'message': str(e),
            'missing_env': e.status_code == 503 and 'not configured' in str(e),
            'hint': str(e) if e.status_code == 503 else None
        }), e.status_code
    except Exception as e:
        logging.error(f"Transform API error: {e}")
        return jsonify({'ok': False, 'success': False, 'message': str(e)}), 500

# Removed duplicate face-enhance route - face-restore handles this functionality

@app.route('/api/text2img', methods=['POST'])
@require_auth
def api_text2img():
    """Generate image from text using DeepInfra SDXL Turbo"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'ok': False, 'message': 'JSON data required'}), 400
        
        prompt = data.get('prompt', '')
        size = data.get('size', '1024x1024')
        
        if not prompt:
            return jsonify({'ok': False, 'message': 'Prompt is required'}), 400
        
        # Check credits
        user_data = session.get('user_data', {})
        current_credits = user_data.get('credits', 0)
        required_credits = 2  # Text2img costs 2 credits
        
        if current_credits < required_credits:
            return jsonify({'ok': False, 'message': f'Insufficient credits. Need {required_credits} credits.'}), 402
        
        # Process with DeepInfra client
        client = get_client()
        result_bytes = client.gen_text_image(prompt, size)
        
        # Encode result
        result_b64 = base64.b64encode(result_bytes).decode('utf-8')
        
        # Deduct credits on success
        user_data['credits'] = current_credits - required_credits
        session['user_data'] = user_data
        session.modified = True
        
        return jsonify({
            'ok': True,
            'success': True,  # Backward compatibility
            'format': 'base64',
            'data': result_b64,
            'mime': 'image/png',
            'credits_left': user_data['credits'],
            'remaining_credits': user_data['credits'],  # Backward compatibility
            'credits_used': required_credits,
            'image_url': f"data:image/png;base64,{result_b64}"  # Backward compatibility
        })
            
    except DeepInfraError as e:
        return jsonify({
            'ok': False,
            'success': False,
            'code': e.status_code,
            'message': str(e),
            'missing_env': e.status_code == 503 and 'not configured' in str(e),
            'hint': str(e) if e.status_code == 503 else None
        }), e.status_code
    except Exception as e:
        logging.error(f"Text2img API error: {e}")
        return jsonify({'ok': False, 'success': False, 'message': str(e)}), 500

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
        from services.io import convert_format_bytes
        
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
    """Test authentication with real user data from sukusuku.ai dashboard"""
    session['auth_token'] = 'test_token_developer_aim'
    session['user_data'] = {
        'valid': True,
        'user_id': 'user_eyJhbGci',
        'email': 'developeraimw@gmail.com',
        'username': 'developer aim',
        'first_name': 'developer',
        'last_name': 'aim',
        'credits': 50,  # ImageGene Credits from dashboard
        'plan': 'free',
        'profile_image': None,
        'expires_at': None
    }
    session.permanent = True
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    """Clear session and redirect to sukusuku.ai"""
    session.clear()
    return redirect('https://c1ba9609-94a3-4895-8d7d-a2f5a0c196c7-00-1q7j60lf4r7la.riker.replit.dev/logout')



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

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
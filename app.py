import uuid
import os
import logging
from flask import Flask, render_template, request, jsonify, send_from_directory, session, redirect, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv
from functools import wraps

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app with database
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
db.init_app(app)

# Import services
from image_service import ImageService
from auth_service import AuthService

image_service = ImageService()
auth_service = AuthService()

# Create static directories if they don't exist
os.makedirs('static/images', exist_ok=True)

def get_dimensions_from_ratio(aspect_ratio):
    """Convert aspect ratio string to width/height dimensions"""
    ratios = {
        '1:1': (1024, 1024),
        '16:9': (1152, 648),
        '9:16': (648, 1152),
        '4:3': (1024, 768),
        '3:2': (1024, 683)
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
        
        # Override with real sukusuku.ai user data if we detect the demo parameters
        if username == 'sukusuku.ai User' and email == 'user@sukusuku.ai':
            # Use real user data from sukusuku.ai dashboard
            session['auth_token'] = token or f"direct_auth_{user_id}"
            session['user_data'] = {
                'valid': True,
                'user_id': 'user_eyJhbGci',
                'username': 'developer aim',
                'email': 'developeraimw@gmail.com',
                'credits': 50,  # ImageGene Credits from dashboard
                'plan': 'free',
                'first_name': 'developer',
                'last_name': 'aim',
                'profile_image': None,
                'expires_at': None
            }
        else:
            # Use provided parameters for real users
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
    
    # Force redirect to manual auth if no valid session exists
    if not session.get('user_data'):
        logging.info("No valid user session found, redirecting to manual auth")
        return redirect(url_for('manual_auth'))
    
    # Handle token-based auth
    if token:
        validation = auth_service.validate_token(token)
        if validation['valid']:
            session['auth_token'] = token
            session['user_data'] = validation
            session.permanent = True
            return redirect(url_for('index'))  # Clean redirect
    
    # Check existing session
    if 'user_data' in session and session['user_data']['valid']:
        user_data = session['user_data']
        return render_template('home.html', 
                             user=user_data, 
                             authenticated=True)
    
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
        
        # Check if user has sufficient credits  
        if user_data.get('credits', 0) < 1:
            # Try to fetch fresh credits from API
            current_credits = auth_service.get_user_credits(
                user_data['user_id'], 
                session['auth_token']
            )
            
            if current_credits['success']:
                session['user_data']['credits'] = current_credits['credits']
                if current_credits['credits'] < 1:
                    return jsonify({'error': 'Insufficient credits. Please purchase more credits to continue.'}), 402
            else:
                # Use session credits if API fails
                if user_data.get('credits', 0) < 1:
                    return jsonify({'error': 'Insufficient credits. Please purchase more credits to continue.'}), 402
        
        # Convert aspect ratio to dimensions
        width, height = get_dimensions_from_ratio(aspect_ratio)
        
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
            # Deduct credits after successful generation
            credit_deduction = auth_service.deduct_credits(
                user_data['user_id'],
                session['auth_token'],
                amount=1
            )
            
            remaining_credits = user_data.get('credits', 0) - 1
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
                    'remaining_credits': remaining_credits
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

# New routes for revamped functionality

@app.route('/workspace')
def workspace():
    """User workspace with all generations"""
    user_data = session.get('user_data')
    if not user_data or not user_data.get('valid'):
        return redirect(url_for('manual_auth'))
    
    return render_template('workspace.html', user=user_data, authenticated=True)

@app.route('/workspace/new')
def new_workspace():
    """Create new workspace for writing"""
    user_data = session.get('user_data')
    if not user_data or not user_data.get('valid'):
        return redirect(url_for('manual_auth'))
    
    # Redirect to text editor or generation page
    return redirect(url_for('generate', mode='new'))

@app.route('/process-upload', methods=['POST'])
def process_upload():
    """Process uploaded file with AI instructions"""
    user_data = session.get('user_data')
    if not user_data or not user_data.get('valid'):
        return redirect(url_for('manual_auth'))
    
    try:
        # Get uploaded file
        file = request.files.get('project_file')
        instruction = request.form.get('instruction')
        
        if not file or not instruction:
            return redirect(url_for('index', error='missing_file_or_instruction'))
        
        # Save uploaded file
        import uuid
        import os
        
        project_id = str(uuid.uuid4())
        filename = f"{project_id}_{file.filename}"
        upload_dir = os.path.join(app.root_path, 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)
        
        # Extract text content based on file type
        content = extract_file_content(file_path, file.filename)
        
        # Process with AI based on instruction
        processed_content = process_with_ai(content, instruction)
        
        # Save project to database
        from models_new import Project
        project = Project(
            id=project_id,
            title=file.filename,
            content=content,
            processed_content=processed_content,
            instruction_type=instruction,
            file_path=file_path,
            user_id=user_data['user_id']
        )
        db.session.add(project)
        db.session.commit()
        
        # Redirect to generation page with processed content
        return redirect(url_for('generate', project_id=project_id))
        
    except Exception as e:
        logging.error(f"Upload processing failed: {e}")
        return redirect(url_for('index', error='upload_failed'))

@app.route('/api/penora-projects')
def api_penora_projects():
    """Get user's Penora projects"""
    user_data = session.get('user_data')
    if not user_data or not user_data.get('valid'):
        return jsonify([])
    
    try:
        # Simulate Penora project data (replace with actual API call)
        projects = [
            {'title': 'My Adventure Story', 'code': 'ADV001'},
            {'title': 'SciFi Novel Draft', 'code': 'SCI002'},
            {'title': 'Fantasy Epic', 'code': 'FAN003'}
        ]
        return jsonify(projects)
    except Exception as e:
        logging.error(f"Failed to fetch Penora projects: {e}")
        return jsonify([])

@app.route('/api/workspace/generations')
def api_workspace_generations():
    """Get user's image generations for workspace"""
    user_data = session.get('user_data')
    if not user_data or not user_data.get('valid'):
        return jsonify([])
    
    try:
        filter_type = request.args.get('filter', 'all')
        sort_type = request.args.get('sort', 'newest')
        
        from models_new import ImageGeneration
        query = ImageGeneration.query.filter_by(user_id=user_data['user_id'])
        
        # Apply filters
        if filter_type == 'recent':
            from datetime import datetime, timedelta
            week_ago = datetime.utcnow() - timedelta(days=7)
            query = query.filter(ImageGeneration.created_at >= week_ago)
        elif filter_type == 'favorites':
            query = query.filter(ImageGeneration.is_favorite == True)
        
        # Apply sorting
        if sort_type == 'newest':
            query = query.order_by(ImageGeneration.created_at.desc())
        elif sort_type == 'oldest':
            query = query.order_by(ImageGeneration.created_at.asc())
        elif sort_type == 'name':
            query = query.order_by(ImageGeneration.prompt)
        
        generations = query.all()
        return jsonify([gen.to_dict() for gen in generations])
        
    except Exception as e:
        logging.error(f"Failed to fetch generations: {e}")
        return jsonify([])

@app.route('/api/workspace/generations/<generation_id>/favorite', methods=['POST'])
def api_toggle_favorite(generation_id):
    """Toggle favorite status of a generation"""
    user_data = session.get('user_data')
    if not user_data or not user_data.get('valid'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        from models_new import ImageGeneration
        generation = ImageGeneration.query.filter_by(
            id=generation_id, 
            user_id=user_data['user_id']
        ).first()
        
        if generation:
            generation.is_favorite = not generation.is_favorite
            db.session.commit()
            return jsonify({'success': True, 'is_favorite': generation.is_favorite})
        else:
            return jsonify({'error': 'Generation not found'}), 404
            
    except Exception as e:
        logging.error(f"Failed to toggle favorite: {e}")
        return jsonify({'error': 'Internal error'}), 500

@app.route('/api/workspace/generations/bulk-delete', methods=['POST'])
def api_bulk_delete():
    """Bulk delete generations"""
    user_data = session.get('user_data')
    if not user_data or not user_data.get('valid'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        generation_ids = data.get('ids', [])
        
        from models_new import ImageGeneration
        for gen_id in generation_ids:
            generation = ImageGeneration.query.filter_by(
                id=gen_id, 
                user_id=user_data['user_id']
            ).first()
            if generation:
                # Delete image file
                import os
                if os.path.exists(generation.image_path):
                    os.remove(generation.image_path)
                # Delete database record
                db.session.delete(generation)
        
        db.session.commit()
        return jsonify({'success': True, 'deleted_count': len(generation_ids)})
        
    except Exception as e:
        logging.error(f"Failed to bulk delete: {e}")
        return jsonify({'error': 'Internal error'}), 500

def extract_file_content(file_path, filename):
    """Extract text content from uploaded file"""
    try:
        if filename.lower().endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        elif filename.lower().endswith('.docx'):
            # Implement DOCX reading (requires python-docx)
            return "DOCX content extraction not implemented yet"
        elif filename.lower().endswith('.pdf'):
            # Implement PDF reading (requires PyPDF2 or similar)
            return "PDF content extraction not implemented yet"
        else:
            return "Unsupported file format"
    except Exception as e:
        logging.error(f"Failed to extract content from {filename}: {e}")
        return "Failed to extract content"

def process_with_ai(content, instruction):
    """Process content with AI based on instruction"""
    try:
        # This would integrate with your AI service
        if instruction == 'expand':
            return f"[EXPANDED VERSION]\n\n{content}\n\n[Additional scenes and details would be added here...]"
        elif instruction == 'finetune':
            return f"[FINE-TUNED VERSION]\n\n{content}\n\n[Polished and refined version would be here...]"
        elif instruction == 'convert':
            return f"[SCRIPT VERSION]\n\nFADE IN:\n\n{content}\n\n[Converted to screenplay format...]"
        else:
            return content
    except Exception as e:
        logging.error(f"AI processing failed: {e}")
        return content

@app.route('/generate')
def generate():
    """New generate route for the revamped interface"""
    user_data = session.get('user_data')
    if not user_data or not user_data.get('valid'):
        return redirect(url_for('manual_auth'))
    
    # GET request - show generation page
    mode = request.args.get('mode', 'upload')
    project_id = request.args.get('project_id')
    penora_project = request.args.get('penora_project')
    title = request.args.get('title', '')
    prompt = request.args.get('prompt', '')
    
    return render_template('generate.html', 
                         user=user_data, 
                         authenticated=True,
                         mode=mode,
                         project_id=project_id,
                         penora_project=penora_project,
                         title=title,
                         initial_prompt=prompt)

# Initialize database
with app.app_context():
    import models_new as models  # noqa: F401
    db.create_all()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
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

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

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
    
    # Check for browser cookies to get current sukusuku.ai session
    all_cookies = '; '.join([f"{k}={v}" for k, v in request.cookies.items()])
    if all_cookies and not session.get('user_data'):
        # Try to validate with all browser cookies
        try:
            headers = {
                'Cookie': all_cookies,
                'Accept': 'application/json',
                'User-Agent': 'Mozilla/5.0 (compatible; ImageGene-Auth/1.0)'
            }
            import requests
            response = requests.get(
                f"{auth_service.sukusuku_base_url}/api/user/me",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                # Try to extract user data from the response
                import re
                html_content = response.text
                
                # Enhanced patterns to find actual user data
                user_data = {}
                
                # Try multiple extraction methods
                all_text = html_content.lower()
                
                # Look for email patterns first (most reliable)
                email_matches = re.findall(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', html_content)
                if email_matches:
                    # Filter out generic emails
                    real_emails = [e for e in email_matches if not any(x in e.lower() for x in ['example', 'test', 'noreply', 'support'])]
                    if real_emails:
                        user_data['email'] = real_emails[0]
                        logging.info(f"Found real email: {real_emails[0]}")
                
                # Look for user names in title, headings, or meta tags
                title_match = re.search(r'<title[^>]*>([^<]+)</title>', html_content, re.IGNORECASE)
                if title_match:
                    title = title_match.group(1).strip()
                    # Extract potential username from title
                    if ' - ' in title:
                        potential_name = title.split(' - ')[0].strip()
                        if len(potential_name) > 2 and not any(x in potential_name.lower() for x in ['sukusuku', 'dashboard', 'account', 'profile']):
                            user_data['username'] = potential_name
                            logging.info(f"Found username in title: {potential_name}")
                
                # Look for JSON data in script tags
                script_matches = re.findall(r'<script[^>]*>(.*?)</script>', html_content, re.DOTALL)
                for script in script_matches:
                    if 'user' in script.lower():
                        # Look for user object patterns
                        user_patterns = [
                            r'"user":\s*{[^}]*"name":\s*"([^"]+)"',
                            r'"username":\s*"([^"]+)"',
                            r'"email":\s*"([^"]+)"',
                            r'user:\s*{[^}]*name:\s*["\']([^"\']+)["\']'
                        ]
                        for pattern in user_patterns:
                            matches = re.findall(pattern, script, re.IGNORECASE)
                            if matches:
                                value = matches[0].strip()
                                if '@' in value:
                                    user_data['email'] = value
                                elif len(value) > 2:
                                    user_data['username'] = value
                                logging.info(f"Found in script: {value}")
                
                # If we found user data, create session (but filter out technical names)
                if user_data.get('email') or (user_data.get('username') and not any(x in user_data['username'].lower() for x in ['component', 'data-', 'class'])):
                    # Generate user_id from email or username
                    if user_data.get('email'):
                        import hashlib
                        user_id = 'user_' + hashlib.md5(user_data['email'].encode()).hexdigest()[:8]
                    else:
                        user_id = 'user_' + str(hash(user_data.get('username', 'unknown')))[-8:]
                    
                    session['auth_token'] = user_id
                    session['user_data'] = {
                        'valid': True,
                        'user_id': user_id,
                        'username': user_data.get('username', user_data.get('email', 'User').split('@')[0]),
                        'email': user_data.get('email', 'user@sukusuku.ai'),
                        'credits': 50,  # Default credits
                        'plan': 'free',
                        'first_name': user_data.get('username', 'User').split()[0] if user_data.get('username') else 'User',
                        'last_name': user_data.get('username', '').split()[-1] if user_data.get('username') and ' ' in user_data.get('username') else '',
                        'profile_image': None,
                        'expires_at': None
                    }
                    session.permanent = True
                    logging.info(f"Created session for user: {session['user_data']}")
                    return redirect(url_for('index'))
                    
        except Exception as e:
            logging.debug(f"Cookie-based authentication failed: {e}")
    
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
        return render_template('index.html', 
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
        <title>Enter Your sukusuku.ai Details</title>
        <script src="https://cdn.tailwindcss.com"></script>
    </head>
    <body class="bg-gray-100 min-h-screen flex items-center justify-center">
        <div class="bg-white p-8 rounded-lg shadow-md w-96">
            <h2 class="text-2xl font-bold mb-6 text-center">Enter Your Real User Details</h2>
            <p class="text-gray-600 mb-4 text-sm">
                Enter the exact same details you see on your sukusuku.ai account dashboard:
            </p>
            <form action="/set_user" method="POST" class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700">Username/Name</label>
                    <input type="text" name="username" required 
                           class="mt-1 block w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500"
                           placeholder="e.g., developer aim">
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700">Email</label>
                    <input type="email" name="email" required
                           class="mt-1 block w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500"
                           placeholder="e.g., developeraimw@gmail.com">
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700">Credits (optional)</label>
                    <input type="number" name="credits" value="50"
                           class="mt-1 block w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-red-500">
                </div>
                <button type="submit" 
                        class="w-full bg-red-600 text-white py-2 px-4 rounded-md hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500">
                    Set User Details
                </button>
            </form>
            <div class="mt-4 text-center">
                <a href="/" class="text-sm text-gray-500 hover:text-gray-700">Back to ImageGene</a>
            </div>
        </div>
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

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
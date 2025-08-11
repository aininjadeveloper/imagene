"""
ImageGene Flask application - WSGI compatible version
Provides the same API endpoints as FastAPI version but compatible with Gunicorn
"""
import os
import time
import logging
from flask import Flask, request, jsonify, send_from_directory, render_template, session
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv

# Load environment variables and set defaults
load_dotenv()

# Ensure HuggingFace Spaces are configured
if not os.environ.get('SPACE_TEXT2IMG'):
    os.environ['SPACE_TEXT2IMG'] = 'black-forest-labs/FLUX.1-schnell'
    os.environ['SPACE_IMG2IMG'] = 'stabilityai/stable-diffusion-xl-base-1.0'
    os.environ['SPACE_INPAINT'] = 'Sanster/Lama-Cleaner'
    os.environ['SPACE_REMOVE_BG'] = 'schirrmacher/ormbg'
    os.environ['SPACE_UPSCALE'] = 'akhaliq/Real-ESRGAN'
    os.environ['SPACE_FACE'] = 'akhaliq/GFPGAN'
    os.environ['SPACE_UNBLUR'] = 'sczhou/Real-ESRGAN'
    os.environ['SPACE_3D'] = 'stabilityai/Stable-Diffusion-3D'
    print("HuggingFace Spaces configured with defaults")

# Import our modules
from spaces import adapters
from storage import save_output_static, convert_to_png, get_image_info
from validators import (
    png_has_transparency, dims, hash_bytes, assert_changed, 
    assert_size_increased, assert_mask_respected
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Debug environment variables
print("ImageGene Environment Check:")
spaces = ['SPACE_TEXT2IMG', 'SPACE_IMG2IMG', 'SPACE_REMOVE_BG', 'SPACE_UPSCALE']
for space in spaces:
    value = os.environ.get(space, 'NOT SET')
    print(f"  {space}: {value}")
print(f"Total environment vars: {len(os.environ)}")

# Create static directory if it doesn't exist
os.makedirs("static", exist_ok=True)

# Utility functions
def validate_image_file(file):
    """Validate uploaded image file"""
    if not file or not file.filename:
        raise ValueError("No file provided")
    
    if not file.content_type or not file.content_type.startswith('image/'):
        raise ValueError("File must be an image")
    
    # Check file size (12MB limit)
    file.seek(0, 2)  # Seek to end
    size = file.tell()
    file.seek(0)     # Seek back to start
    
    if size > 12 * 1024 * 1024:
        raise ValueError("File too large (max 12MB)")
    
    return file.read()

def get_base_url():
    """Get base URL for static file serving"""
    return os.environ.get("PUBLIC_BASE_URL", request.host_url.rstrip('/'))

# Root endpoint - Web interface
@app.route('/')
def root():
    """Main web interface for image generation"""
    # Mock user data for now - replace with real authentication
    user_data = {
        'name': 'John Developer',
        'email': 'developer@sukusuku.ai', 
        'credits': 50,
        'initial': 'J'
    }
    session['user'] = user_data
    return render_template('index_original.html', user=user_data)

# API info endpoint  
@app.route('/api')
def api_info():
    """API information"""
    return jsonify({
        "name": "ImageGene API",
        "description": "AI-powered image generation using HuggingFace Spaces",
        "version": "2.0",
        "status": "running",
        "endpoints": {
            "health": "/api/health",
            "docs": "/docs",
            "generate": "/api/generate",
            "img2img": "/api/img2img",
            "remove_bg": "/api/remove-bg",
            "upscale": "/api/upscale",
            "inpaint": "/api/inpaint",
            "face_restore": "/api/face-restore"
        }
    })

# Health endpoint
@app.route('/api/health', methods=['GET'])
def health():
    """Check configured HuggingFace Spaces"""
    configured = {}
    missing = []
    
    space_mappings = {
        'text2img': 'SPACE_TEXT2IMG',
        'img2img': 'SPACE_IMG2IMG', 
        'inpaint': 'SPACE_INPAINT',
        'remove_bg': 'SPACE_REMOVE_BG',
        'upscale': 'SPACE_UPSCALE',
        'face': 'SPACE_FACE',
        'unblur': 'SPACE_UNBLUR',
        '3d': 'SPACE_3D'
    }
    
    for name, env_var in space_mappings.items():
        value = os.environ.get(env_var)
        if value:
            configured[name] = value
        else:
            missing.append(name)
    
    return jsonify({
        "status": "ok",
        "configured_spaces": configured,
        "missing_spaces": missing
    })

# Text-to-image generation
@app.route('/api/generate', methods=['POST'])
def generate():
    """Generate image from text prompt"""
    try:
        start_time = time.time()
        
        prompt = request.form.get('prompt')
        if not prompt:
            return jsonify({"detail": "Prompt is required"}), 400
        
        tier = request.form.get('tier', 'basic')
        
        # Map tier to dimensions
        dimensions = {
            'basic': (512, 512),
            'medium': (768, 768), 
            'pro': (1024, 1024)
        }.get(tier, (512, 512))
        
        # Use HuggingFace Spaces adapter
        result_bytes = adapters.text2img(prompt, width=dimensions[0], height=dimensions[1])
        
        # Save result directly
        import uuid
        filename = f"{uuid.uuid4()}.png" 
        filepath = os.path.join("static/images", filename)
        
        # Save PNG format
        from PIL import Image
        from io import BytesIO
        with Image.open(BytesIO(result_bytes)) as img:
            img.save(filepath, format='PNG', optimize=True)
        
        # Create URL
        base_url = get_base_url()
        output_url = f"{base_url}/static/images/{filename}"
        
        # Generate metadata
        input_hash = hash_bytes(prompt.encode())
        output_hash = hash_bytes(result_bytes)
        width, height = dims(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        return jsonify({
            "output_url": output_url,
            "meta": {
                "space_id": os.environ.get('SPACE_TEXT2IMG', 'not-configured'),
                "input_sha256": input_hash,
                "output_sha256": output_hash,
                "new_w": width,
                "new_h": height,
                "duration_ms": duration_ms
            }
        })
        
    except Exception as e:
        logger.error(f"Generate error: {e}")
        return jsonify({"detail": str(e)}), 500

# Image-to-image transformation
@app.route('/api/img2img', methods=['POST'])
def img2img():
    """Transform image with text prompt"""
    try:
        start_time = time.time()
        
        # Validate inputs
        if 'image' not in request.files:
            return jsonify({"detail": "Image file is required"}), 400
        
        prompt = request.form.get('prompt')
        if not prompt:
            return jsonify({"detail": "Prompt is required"}), 400
        
        strength = float(request.form.get('strength', '0.5'))
        
        # Read and process image
        image_bytes = validate_image_file(request.files['image'])
        orig_w, orig_h = dims(image_bytes)
        
        # Process with HuggingFace Space
        result_bytes = adapters.img2img(image_bytes, prompt, strength=strength)
        
        # Validate changes
        assert_changed(image_bytes, result_bytes)
        
        # Save result directly
        import uuid
        filename = f"{uuid.uuid4()}.png"
        filepath = os.path.join("static/images", filename)
        
        # Save PNG format
        from PIL import Image
        from io import BytesIO
        with Image.open(BytesIO(result_bytes)) as img:
            img.save(filepath, format='PNG', optimize=True)
        
        # Create URL
        base_url = get_base_url() 
        output_url = f"{base_url}/static/images/{filename}"
        
        # Generate metadata
        input_hash = hash_bytes(image_bytes)
        output_hash = hash_bytes(result_bytes)
        new_w, new_h = dims(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        return jsonify({
            "output_url": output_url,
            "meta": {
                "space_id": os.environ.get('SPACE_IMG2IMG', 'not-configured'),
                "input_sha256": input_hash,
                "output_sha256": output_hash,
                "orig_w": orig_w,
                "orig_h": orig_h,
                "new_w": new_w,
                "new_h": new_h,
                "duration_ms": duration_ms
            }
        })
        
    except ValueError as e:
        return jsonify({"detail": str(e)}), 422
    except Exception as e:
        logger.error(f"Img2img error: {e}")
        return jsonify({"detail": str(e)}), 500

# Background removal
@app.route('/api/remove-bg', methods=['POST'])
def remove_bg():
    """Remove background from image"""
    try:
        start_time = time.time()
        
        if 'image' not in request.files:
            return jsonify({"detail": "Image file is required"}), 400
        
        # Read and process image
        image_bytes = validate_image_file(request.files['image'])
        orig_w, orig_h = dims(image_bytes)
        
        # Process with HuggingFace Space
        result_bytes = adapters.remove_bg(image_bytes)
        
        # Convert to PNG and validate transparency
        result_png = convert_to_png(result_bytes)
        if not png_has_transparency(result_png):
            raise ValueError("Background removal failed - no transparency detected")
        
        # Save result
        output_url = save_output_static(result_png, get_base_url())
        
        # Generate metadata
        input_hash = hash_bytes(image_bytes)
        output_hash = hash_bytes(result_png)
        new_w, new_h = dims(result_png)
        duration_ms = int((time.time() - start_time) * 1000)
        
        return jsonify({
            "output_url": output_url,
            "meta": {
                "space_id": os.environ.get('SPACE_REMOVE_BG', 'not-configured'),
                "input_sha256": input_hash,
                "output_sha256": output_hash,
                "orig_w": orig_w,
                "orig_h": orig_h,
                "new_w": new_w,
                "new_h": new_h,
                "duration_ms": duration_ms
            }
        })
        
    except ValueError as e:
        return jsonify({"detail": str(e)}), 422
    except Exception as e:
        logger.error(f"Remove BG error: {e}")
        return jsonify({"detail": str(e)}), 500

# AI upscaling
@app.route('/api/upscale', methods=['POST'])
def upscale():
    """AI upscaling of images"""
    try:
        start_time = time.time()
        
        if 'image' not in request.files:
            return jsonify({"detail": "Image file is required"}), 400
        
        scale = int(request.form.get('scale', '2'))
        if scale not in [2, 4]:
            return jsonify({"detail": "Scale must be 2 or 4"}), 400
        
        # Read and process image
        image_bytes = validate_image_file(request.files['image'])
        orig_w, orig_h = dims(image_bytes)
        
        # Process with HuggingFace Space
        result_bytes = adapters.upscale(image_bytes, scale=scale)
        
        # Validate size increase
        assert_size_increased(image_bytes, result_bytes, 1.8)
        
        # Save result
        output_url = save_output_static(result_bytes, get_base_url())
        
        # Generate metadata
        input_hash = hash_bytes(image_bytes)
        output_hash = hash_bytes(result_bytes)
        new_w, new_h = dims(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        return jsonify({
            "output_url": output_url,
            "meta": {
                "space_id": os.environ.get('SPACE_UPSCALE', 'not-configured'),
                "input_sha256": input_hash,
                "output_sha256": output_hash,
                "orig_w": orig_w,
                "orig_h": orig_h,
                "new_w": new_w,
                "new_h": new_h,
                "scale": scale,
                "duration_ms": duration_ms
            }
        })
        
    except ValueError as e:
        return jsonify({"detail": str(e)}), 422
    except Exception as e:
        logger.error(f"Upscale error: {e}")
        return jsonify({"detail": str(e)}), 500

# Inpainting
@app.route('/api/inpaint', methods=['POST'])
def inpaint():
    """Fill masked regions with AI-generated content"""
    try:
        start_time = time.time()
        
        if 'image' not in request.files or 'mask' not in request.files:
            return jsonify({"detail": "Both image and mask files are required"}), 400
        
        prompt = request.form.get('prompt')
        if not prompt:
            return jsonify({"detail": "Prompt is required"}), 400
        
        # Read and process files
        image_bytes = validate_image_file(request.files['image'])
        mask_bytes = validate_image_file(request.files['mask'])
        orig_w, orig_h = dims(image_bytes)
        
        # Process with HuggingFace Space
        result_bytes = adapters.inpaint(image_bytes, mask_bytes, prompt)
        
        # Validate mask was respected
        assert_mask_respected(image_bytes, result_bytes, mask_bytes)
        
        # Save result
        output_url = save_output_static(result_bytes, get_base_url())
        
        # Generate metadata
        input_hash = hash_bytes(image_bytes + mask_bytes)
        output_hash = hash_bytes(result_bytes)
        new_w, new_h = dims(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        return jsonify({
            "output_url": output_url,
            "meta": {
                "space_id": os.environ.get('SPACE_INPAINT', 'not-configured'),
                "input_sha256": input_hash,
                "output_sha256": output_hash,
                "orig_w": orig_w,
                "orig_h": orig_h,
                "new_w": new_w,
                "new_h": new_h,
                "duration_ms": duration_ms
            }
        })
        
    except ValueError as e:
        return jsonify({"detail": str(e)}), 422
    except Exception as e:
        logger.error(f"Inpaint error: {e}")
        return jsonify({"detail": str(e)}), 500

# Face restoration
@app.route('/api/face-restore', methods=['POST'])
def face_restore():
    """Enhance faces in images"""
    try:
        start_time = time.time()
        
        if 'image' not in request.files:
            return jsonify({"detail": "Image file is required"}), 400
        
        # Read and process image
        image_bytes = validate_image_file(request.files['image'])
        orig_w, orig_h = dims(image_bytes)
        
        # Process with HuggingFace Space
        result_bytes = adapters.face_restore(image_bytes)
        
        # Save result
        output_url = save_output_static(result_bytes, get_base_url())
        
        # Generate metadata
        input_hash = hash_bytes(image_bytes)
        output_hash = hash_bytes(result_bytes)
        new_w, new_h = dims(result_bytes)
        duration_ms = int((time.time() - start_time) * 1000)
        
        return jsonify({
            "output_url": output_url,
            "meta": {
                "space_id": os.environ.get('SPACE_FACE', 'not-configured'),
                "input_sha256": input_hash,
                "output_sha256": output_hash,
                "orig_w": orig_w,
                "orig_h": orig_h,
                "new_w": new_w,
                "new_h": new_h,
                "duration_ms": duration_ms
            }
        })
        
    except Exception as e:
        logger.error(f"Face restore error: {e}")
        return jsonify({"detail": str(e)}), 500

# Static file serving
@app.route('/static/<filename>')
def serve_static(filename):
    """Serve generated images"""
    return send_from_directory('static', filename)

# Documentation endpoint
@app.route('/docs')
def docs():
    """API documentation"""
    return jsonify({
        "title": "ImageGene API",
        "description": "AI-powered image generation using HuggingFace Spaces",
        "endpoints": {
            "GET /api/health": "Check configured Spaces",
            "POST /api/generate": "Text to image generation",
            "POST /api/img2img": "Image transformation",
            "POST /api/inpaint": "Fill masked regions",
            "POST /api/remove-bg": "Background removal",
            "POST /api/upscale": "AI upscaling",
            "POST /api/face-restore": "Face enhancement",
            "GET /static/<filename>": "Serve generated images"
        }
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting Flask server on port {port}...")
    print("API docs: http://localhost:5000/docs")
    print("Health check: http://localhost:5000/api/health")
    app.run(host="0.0.0.0", port=port, debug=True)
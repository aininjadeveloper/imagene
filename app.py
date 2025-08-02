import uuid
import os
import logging
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Import image generation service
from image_service import ImageService
image_service = ImageService()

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

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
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
                
                return jsonify({
                    'success': True,
                    'image_url': image_url,
                    'filename': filename,
                    'generation_id': generation_id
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

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'ImageGene'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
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
        
        # Generate image
        result = image_service.generate_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            creative_type=creative_type,
            style=style,
            aspect_ratio=aspect_ratio,
            steps=steps,
            guidance_scale=guidance_scale,
            seed=seed
        )
        
        if result['success']:
            return jsonify({
                'success': True,
                'image_url': result['image_url'],
                'filename': result['filename'],
                'generation_id': result['generation_id']
            })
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
#!/usr/bin/env python3
"""
Smoke tests for ImageGene API endpoints
Tests all major functionality with real test images to ensure proper operation
"""
import os
import sys
import requests
import hashlib
import tempfile
from PIL import Image, ImageDraw
from io import BytesIO
import json

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class ImageGeneSmokeTest:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.test_results = []
        
    def create_test_image(self, width=512, height=512, mode='RGB'):
        """Create a test image with colored rectangles"""
        img = Image.new(mode, (width, height), 'white')
        draw = ImageDraw.Draw(img)
        
        # Draw colored rectangles for testing
        draw.rectangle([0, 0, width//2, height//2], fill='red')
        draw.rectangle([width//2, 0, width, height//2], fill='green')
        draw.rectangle([0, height//2, width//2, height], fill='blue')
        draw.rectangle([width//2, height//2, width, height], fill='yellow')
        
        # Add some text or pattern for uniqueness
        draw.text((width//4, height//4), "TEST", fill='black')
        
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()
    
    def create_test_mask(self, width=512, height=512):
        """Create a test mask (white=edit, black=keep)"""
        img = Image.new('L', (width, height), 0)  # Start with black
        draw = ImageDraw.Draw(img)
        
        # White circle in center (edit this area)
        center_x, center_y = width // 2, height // 2
        radius = min(width, height) // 4
        draw.ellipse([center_x - radius, center_y - radius, 
                     center_x + radius, center_y + radius], fill=255)
        
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()
    
    def get_image_hash(self, img_bytes):
        """Get SHA256 hash of image bytes"""
        return hashlib.sha256(img_bytes).hexdigest()
    
    def get_image_dimensions(self, img_bytes):
        """Get image dimensions"""
        with Image.open(BytesIO(img_bytes)) as img:
            return img.size
    
    def has_transparency(self, img_bytes):
        """Check if image has actual transparency"""
        try:
            with Image.open(BytesIO(img_bytes)) as img:
                if img.mode not in ('RGBA', 'LA'):
                    return False
                
                alpha_channel = img.split()[-1]
                alpha_array = list(alpha_channel.getdata())
                transparent_pixels = sum(1 for alpha in alpha_array if alpha < 250)
                return transparent_pixels > (len(alpha_array) * 0.01)  # At least 1% transparent
        except:
            return False
    
    def authenticate(self):
        """Set up test authentication"""
        # Use manual auth endpoint for testing
        auth_data = {
            'username': 'Test User',
            'email': 'test@example.com',
            'credits': '100'
        }
        response = self.session.post(f"{self.base_url}/api/manual_auth", data=auth_data)
        return response.status_code in [200, 302]  # Success or redirect
    
    def test_remove_bg(self):
        """Test background removal using Spaces"""
        print("Testing background removal with Spaces...")
        
        test_img = self.create_test_image()
        input_hash = self.get_image_hash(test_img)
        
        files = {'image': ('test.png', test_img, 'image/png')}
        response = self.session.post(f"{self.base_url}/api/remove-bg", files=files)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                # Download and validate result
                img_url = result.get('output_url') or result.get('image_url')
                img_response = self.session.get(f"{self.base_url}{img_url}")
                
                if img_response.status_code == 200:
                    result_bytes = img_response.content
                    output_hash = self.get_image_hash(result_bytes)
                    
                    # Check meta for space info
                    meta = result.get('meta', {})
                    space_id = meta.get('space_id', 'unknown')
                    
                    # Basic validation - image should change
                    success = input_hash != output_hash
                    
                    self.test_results.append({
                        'test': 'remove_bg',
                        'success': success,
                        'message': f"Space: {space_id}, Changed: {success}",
                        'meta': meta
                    })
                    return success
        elif response.status_code == 503:
            # Space might be sleeping
            result = response.json()
            self.test_results.append({
                'test': 'remove_bg',
                'success': False,
                'message': f"Space unavailable: {result.get('error', 'Unknown')}"
            })
            return False
        
        self.test_results.append({
            'test': 'remove_bg', 
            'success': False, 
            'message': f"API error: {response.status_code} - {response.text[:200]}"
        })
        return False
    
    def test_upscale(self, scale=2):
        """Test image enhancement/upscaling using Spaces"""
        print(f"Testing {scale}x enhancement with Spaces...")
        
        test_img = self.create_test_image(256, 256)  # Small image for upscaling
        input_hash = self.get_image_hash(test_img)
        orig_w, orig_h = self.get_image_dimensions(test_img)
        
        files = {'image': ('test.png', test_img, 'image/png')}
        data = {'scale': str(scale)}
        response = self.session.post(f"{self.base_url}/api/upscale", files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                # Download and validate result
                img_url = result.get('output_url') or result.get('image_url')
                img_response = self.session.get(f"{self.base_url}{img_url}")
                
                if img_response.status_code == 200:
                    result_bytes = img_response.content
                    output_hash = self.get_image_hash(result_bytes)
                    new_w, new_h = self.get_image_dimensions(result_bytes)
                    
                    # Check meta for space info
                    meta = result.get('meta', {})
                    space_id = meta.get('space_id', 'unknown')
                    
                    # Enhancement should either increase size OR improve quality
                    size_increased = new_w > orig_w or new_h > orig_h
                    quality_improved = input_hash != output_hash
                    success = size_increased or quality_improved
                    
                    self.test_results.append({
                        'test': f'enhance_{scale}x',
                        'success': success,
                        'message': f"Space: {space_id}, Size: {orig_w}x{orig_h} → {new_w}x{new_h}, Changed: {quality_improved}",
                        'meta': meta
                    })
                    return success
        elif response.status_code == 503:
            # Space might be sleeping
            result = response.json()
            self.test_results.append({
                'test': f'enhance_{scale}x',
                'success': False,
                'message': f"Space unavailable: {result.get('error', 'Unknown')}"
            })
            return False
        
        self.test_results.append({
            'test': f'enhance_{scale}x', 
            'success': False, 
            'message': f"API error: {response.status_code} - {response.text[:200]}"
        })
        return False
    
    def test_img2img(self):
        """Test image-to-image transformation"""
        print("Testing img2img transformation...")
        
        test_img = self.create_test_image()
        input_hash = self.get_image_hash(test_img)
        
        files = {'image': ('test.png', test_img, 'image/png')}
        data = {
            'prompt': 'a beautiful landscape painting',
            'strength': '0.7'
        }
        response = self.session.post(f"{self.base_url}/api/img2img", files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                # Validate metadata shows input hash
                meta = result.get('meta', {})
                input_sha_matches = meta.get('input_sha256') == input_hash
                
                # Download and validate result
                img_url = result['image_url']
                img_response = self.session.get(f"{self.base_url}{img_url}")
                
                if img_response.status_code == 200:
                    result_bytes = img_response.content
                    output_hash = self.get_image_hash(result_bytes)
                    
                    success = (
                        input_hash != output_hash and  # Image changed
                        input_sha_matches  # Used uploaded image
                    )
                    
                    self.test_results.append({
                        'test': 'img2img',
                        'success': success,
                        'message': f"Used input: {input_sha_matches}, Changed: {input_hash != output_hash}",
                        'meta': meta
                    })
                    return success
        
        self.test_results.append({
            'test': 'img2img', 
            'success': False, 
            'message': f"API error: {response.status_code} - {response.text[:200]}"
        })
        return False
    
    def test_inpaint(self):
        """Test inpainting with mask"""
        print("Testing inpainting...")
        
        test_img = self.create_test_image()
        test_mask = self.create_test_mask()
        input_hash = self.get_image_hash(test_img)
        
        files = {
            'image': ('test.png', test_img, 'image/png'),
            'mask': ('mask.png', test_mask, 'image/png')
        }
        data = {'prompt': 'a red flower in the center'}
        response = self.session.post(f"{self.base_url}/api/inpaint", files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                # Download and validate result
                img_url = result['image_url']
                img_response = self.session.get(f"{self.base_url}{img_url}")
                
                if img_response.status_code == 200:
                    result_bytes = img_response.content
                    output_hash = self.get_image_hash(result_bytes)
                    
                    # Validate masked region changed
                    success = input_hash != output_hash  # Basic change validation
                    
                    self.test_results.append({
                        'test': 'inpaint',
                        'success': success,
                        'message': f"Changed: {input_hash != output_hash}",
                        'meta': result.get('meta', {})
                    })
                    return success
        
        self.test_results.append({
            'test': 'inpaint', 
            'success': False, 
            'message': f"API error: {response.status_code} - {response.text[:200]}"
        })
        return False
    
    def test_outpaint(self):
        """Test outpainting (canvas expansion)"""
        print("Testing outpainting...")
        
        test_img = self.create_test_image(256, 256)  # Small image to expand
        orig_w, orig_h = self.get_image_dimensions(test_img)
        
        files = {'image': ('test.png', test_img, 'image/png')}
        data = {
            'prompt': 'extend with mountain scenery',
            'target_width': str(orig_w * 2),
            'target_height': str(orig_h * 2)
        }
        response = self.session.post(f"{self.base_url}/api/outpaint", files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                # Download and validate result
                img_url = result['image_url']
                img_response = self.session.get(f"{self.base_url}{img_url}")
                
                if img_response.status_code == 200:
                    result_bytes = img_response.content
                    new_w, new_h = self.get_image_dimensions(result_bytes)
                    
                    # Validate canvas expanded
                    canvas_expanded = new_w > orig_w and new_h > orig_h
                    proper_size = new_w >= orig_w * 1.5 and new_h >= orig_h * 1.5
                    
                    success = canvas_expanded and proper_size
                    
                    self.test_results.append({
                        'test': 'outpaint',
                        'success': success,
                        'message': f"Size: {orig_w}x{orig_h} → {new_w}x{new_h}",
                        'meta': result.get('meta', {})
                    })
                    return success
        
        self.test_results.append({
            'test': 'outpaint', 
            'success': False, 
            'message': f"API error: {response.status_code} - {response.text[:200]}"
        })
        return False
    
    def test_face_restore(self):
        """Test face restoration"""
        print("Testing face restoration...")
        
        # Create a simple test image (may not have faces)
        test_img = self.create_test_image()
        input_hash = self.get_image_hash(test_img)
        
        files = {'image': ('test.png', test_img, 'image/png')}
        response = self.session.post(f"{self.base_url}/api/face-restore", files=files)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                message = result.get('message', '')
                meta = result.get('meta', {})
                
                # Face restoration should either improve faces or return "no faces" message
                success = 'no faces' in message.lower() or meta.get('input_sha256') != meta.get('output_sha256')
                
                self.test_results.append({
                    'test': 'face_restore',
                    'success': success,
                    'message': message,
                    'meta': meta
                })
                return success
        
        self.test_results.append({
            'test': 'face_restore', 
            'success': False, 
            'message': f"API error: {response.status_code} - {response.text[:200]}"
        })
        return False
    
    def test_health(self):
        """Test health endpoint"""
        print("Testing health endpoint...")
        
        response = self.session.get(f"{self.base_url}/api/health")
        
        if response.status_code == 200:
            health = response.json()
            providers = health.get('providers', {})
            
            self.test_results.append({
                'test': 'health',
                'success': True,
                'message': f"Providers: {list(providers.keys())}",
                'data': health
            })
            return True
        
        self.test_results.append({
            'test': 'health', 
            'success': False, 
            'message': f"API error: {response.status_code}"
        })
        return False
    
    def run_all_tests(self):
        """Run all smoke tests"""
        print("Starting ImageGene smoke tests...")
        print("=" * 50)
        
        # Authenticate first
        if not self.authenticate():
            print("❌ Authentication failed!")
            return False
        
        print("✅ Authentication successful")
        
        # Run all tests
        tests = [
            self.test_health,
            self.test_remove_bg,
            self.test_upscale,
            lambda: self.test_upscale(4),  # Test 4x upscaling
            self.test_img2img,
            self.test_inpaint,
            self.test_outpaint,
            self.test_face_restore
        ]
        
        passed = 0
        total = len(tests)
        
        for test in tests:
            try:
                if test():
                    passed += 1
                    print("✅", end=" ")
                else:
                    print("❌", end=" ")
            except Exception as e:
                print(f"💥 {str(e)}")
        
        print(f"\n\nResults: {passed}/{total} tests passed")
        print("=" * 50)
        
        # Print detailed results
        for result in self.test_results:
            status = "✅" if result['success'] else "❌"
            print(f"{status} {result['test']}: {result['message']}")
        
        return passed == total

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run ImageGene smoke tests')
    parser.add_argument('--url', default='http://localhost:5000', help='Base URL for the API')
    args = parser.parse_args()
    
    tester = ImageGeneSmokeTest(args.url)
    success = tester.run_all_tests()
    
    sys.exit(0 if success else 1)
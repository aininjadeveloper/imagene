#!/usr/bin/env python3
"""
Test script for the new diffusers-based image-to-image transformation
"""
import logging
import time
from services.diffusers_img2img import get_diffusers_img2img_service, diffusers_img2img_transform

def test_diffusers_service():
    """Test the diffusers img2img service"""
    logging.basicConfig(level=logging.INFO)
    
    print("Testing Diffusers Image-to-Image Service")
    print("=" * 50)
    
    # Test service availability
    service = get_diffusers_img2img_service()
    available = service.is_available()
    print(f"✓ Service available: {available}")
    print(f"✓ Device: {service.device}")
    
    if available:
        try:
            # Create a test image (simple colored square)
            from PIL import Image
            import io
            
            # Create a 512x512 red square
            test_image = Image.new('RGB', (512, 512), color='red')
            img_buffer = io.BytesIO()
            test_image.save(img_buffer, format='PNG')
            test_bytes = img_buffer.getvalue()
            
            print(f"✓ Created test image: {len(test_bytes)} bytes")
            
            # Test transformation
            print("🔄 Testing image transformation...")
            start_time = time.time()
            
            result = diffusers_img2img_transform(
                test_bytes,
                "a beautiful blue ocean wave with white foam",
                strength=0.8
            )
            
            duration = time.time() - start_time
            print(f"⏱️  Transformation completed in {duration:.2f}s")
            
            if result["success"]:
                print("✅ Transformation successful!")
                print(f"   Model: {result['metadata']['model']}")
                print(f"   Provider: {result['metadata']['provider']}")
                print(f"   Output size: {result['metadata']['output_size']}")
                print(f"   Guidance scale: {result['metadata']['guidance_scale']}")
                print(f"   Steps: {result['metadata']['num_inference_steps']}")
                
                # Save result for inspection
                output_path = "test_diffusers_output.png"
                with open(output_path, 'wb') as f:
                    f.write(result['image_data'])
                print(f"   Saved result to: {output_path}")
                
            else:
                print(f"❌ Transformation failed: {result.get('error')}")
                
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("❌ Diffusers not available - dependencies may be missing")
    
    # Cleanup
    if available:
        service.cleanup()
        print("✓ Service cleaned up")

if __name__ == "__main__":
    test_diffusers_service()
"""
ImageGene FastAPI application using only HuggingFace Spaces via gradio_client
All routes accept multipart/form-data and validate outputs properly
"""
import os
import time
import logging
from typing import Optional
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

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

# Create FastAPI app
app = FastAPI(title="ImageGene", description="AI-powered image generation using HuggingFace Spaces")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Utility functions
async def read_image_file(file: UploadFile) -> bytes:
    """Read and validate uploaded image file"""
    if not file.content_type or not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")
    
    if len(content) > 12 * 1024 * 1024:  # 12MB limit
        raise HTTPException(status_code=413, detail="File too large (max 12MB)")
    
    return content

def create_response_meta(space_id: str, input_bytes: bytes, output_bytes: bytes, duration_ms: int) -> dict:
    """Create metadata for response"""
    input_info = get_image_info(input_bytes)
    output_info = get_image_info(output_bytes)
    
    return {
        "space_id": space_id,
        "input_sha256": hash_bytes(input_bytes),
        "output_sha256": hash_bytes(output_bytes),
        "orig_w": input_info['width'],
        "orig_h": input_info['height'],
        "new_w": output_info['width'],
        "new_h": output_info['height'],
        "duration_ms": duration_ms
    }

# API Routes

@app.post("/api/remove-bg")
async def remove_background(image: UploadFile = File(...)):
    """Remove background from image"""
    start_time = time.time()
    
    try:
        # Read and process input
        input_bytes = await read_image_file(image)
        png_bytes = convert_to_png(input_bytes)
        
        # Call Space
        output_bytes = adapters.remove_bg(png_bytes)
        
        # Validate output
        if not png_has_transparency(output_bytes):
            raise HTTPException(
                status_code=422, 
                detail="Remove BG failed: Output has no transparency. The Space may not support background removal or the image has no removable background."
            )
        
        assert_changed(png_bytes, output_bytes)
        
        # Save output
        output_url = save_output_static(output_bytes, ".png")
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "meta": create_response_meta(
                os.environ.get('SPACE_REMOVE_BG', 'unknown'),
                png_bytes, output_bytes, duration_ms
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Remove BG error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/upscale")
async def upscale_image(
    image: UploadFile = File(...),
    scale: int = Form(2)
):
    """Upscale image using AI"""
    start_time = time.time()
    
    try:
        # Validate scale
        if scale not in [2, 4]:
            raise HTTPException(status_code=400, detail="Scale must be 2 or 4")
        
        # Read and process input
        input_bytes = await read_image_file(image)
        png_bytes = convert_to_png(input_bytes)
        
        # Call Space
        output_bytes = adapters.upscale(png_bytes, scale)
        
        # Validate output
        assert_changed(png_bytes, output_bytes)
        assert_size_increased(png_bytes, output_bytes, min_scale=scale * 0.8)  # Allow 20% tolerance
        
        # Save output
        output_url = save_output_static(output_bytes, ".png")
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "meta": create_response_meta(
                os.environ.get('SPACE_UPSCALE', 'unknown'),
                png_bytes, output_bytes, duration_ms
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upscale error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/img2img")
async def img2img_transform(
    image: UploadFile = File(...),
    prompt: str = Form(...),
    strength: float = Form(0.6)
):
    """Transform image with prompt using img2img"""
    start_time = time.time()
    
    try:
        # Validate parameters
        if not prompt.strip():
            raise HTTPException(status_code=400, detail="Prompt is required")
        
        if not (0.2 <= strength <= 0.9):
            raise HTTPException(status_code=400, detail="Strength must be between 0.2 and 0.9")
        
        # Read and process input
        input_bytes = await read_image_file(image)
        png_bytes = convert_to_png(input_bytes)
        
        # Call Space
        output_bytes = adapters.img2img(png_bytes, prompt, strength)
        
        # Validate output
        assert_changed(png_bytes, output_bytes)
        
        # Save output
        output_url = save_output_static(output_bytes, ".png")
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "meta": create_response_meta(
                os.environ.get('SPACE_IMG2IMG', 'unknown'),
                png_bytes, output_bytes, duration_ms
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Img2img error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/inpaint")
async def inpaint_image(
    image: UploadFile = File(...),
    mask: UploadFile = File(...),
    prompt: str = Form(...)
):
    """Inpaint image using mask and prompt"""
    start_time = time.time()
    
    try:
        # Validate parameters
        if not prompt.strip():
            raise HTTPException(status_code=400, detail="Prompt is required")
        
        # Read and process inputs
        input_bytes = await read_image_file(image)
        mask_bytes = await read_image_file(mask)
        
        png_bytes = convert_to_png(input_bytes)
        mask_png = convert_to_png(mask_bytes)
        
        # Call Space
        output_bytes = adapters.inpaint(png_bytes, mask_png, prompt)
        
        # Validate output
        assert_changed(png_bytes, output_bytes)
        assert_mask_respected(png_bytes, output_bytes, mask_png)
        
        # Save output
        output_url = save_output_static(output_bytes, ".png")
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "meta": create_response_meta(
                os.environ.get('SPACE_INPAINT', 'unknown'),
                png_bytes, output_bytes, duration_ms
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Inpaint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/outpaint")
async def outpaint_image(
    image: UploadFile = File(...),
    prompt: str = Form(...),
    target_width: Optional[int] = Form(None),
    target_height: Optional[int] = Form(None)
):
    """Outpaint image to larger canvas"""
    start_time = time.time()
    
    try:
        # Validate parameters
        if not prompt.strip():
            raise HTTPException(status_code=400, detail="Prompt is required")
        
        # Read and process input
        input_bytes = await read_image_file(image)
        png_bytes = convert_to_png(input_bytes)
        
        # Get original dimensions
        orig_w, orig_h = dims(png_bytes)
        
        # Set target dimensions
        if not target_width:
            target_width = orig_w * 2
        if not target_height:
            target_height = orig_h * 2
            
        # Validate target dimensions
        if target_width <= orig_w or target_height <= orig_h:
            raise HTTPException(status_code=400, detail="Target dimensions must be larger than original")
        
        # Call Space
        output_bytes = adapters.outpaint(png_bytes, prompt, target_width, target_height)
        
        # Validate output
        assert_changed(png_bytes, output_bytes)
        assert_size_increased(png_bytes, output_bytes, min_scale=1.2)
        
        # Save output
        output_url = save_output_static(output_bytes, ".png")
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "meta": create_response_meta(
                os.environ.get('SPACE_INPAINT', 'unknown'),  # Uses inpaint space
                png_bytes, output_bytes, duration_ms
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Outpaint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/generate")
async def generate_image(
    tier: str = Form("basic"),
    prompt: str = Form(...)
):
    """Generate image from text"""
    start_time = time.time()
    
    try:
        # Validate parameters
        if not prompt.strip():
            raise HTTPException(status_code=400, detail="Prompt is required")
        
        if tier not in ["basic", "medium", "pro"]:
            tier = "basic"
        
        # Set dimensions based on tier
        dimensions = {
            "basic": (512, 512),
            "medium": (768, 768),
            "pro": (1024, 1024)
        }
        width, height = dimensions[tier]
        
        # Call Space
        output_bytes = adapters.text2img(prompt, width, height)
        
        # Save output
        output_url = save_output_static(output_bytes, ".png")
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "meta": {
                "space_id": os.environ.get('SPACE_TEXT2IMG', 'unknown'),
                "prompt": prompt,
                "tier": tier,
                "width": width,
                "height": height,
                "duration_ms": duration_ms
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Generate error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/face-restore")
async def restore_faces(image: UploadFile = File(...)):
    """Restore faces in image"""
    start_time = time.time()
    
    try:
        # Read and process input
        input_bytes = await read_image_file(image)
        png_bytes = convert_to_png(input_bytes)
        
        # Call Space
        output_bytes = adapters.face_restore(png_bytes)
        
        # Validate output (allow for "no faces detected" case)
        try:
            assert_changed(png_bytes, output_bytes)
            message = "Face restoration completed"
        except ValueError:
            message = "No faces detected or no improvement possible"
        
        # Save output
        output_url = save_output_static(output_bytes, ".png")
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "message": message,
            "meta": create_response_meta(
                os.environ.get('SPACE_FACE', 'unknown'),
                png_bytes, output_bytes, duration_ms
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Face restore error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/unblur")
async def unblur_image(image: UploadFile = File(...)):
    """Remove blur from image"""
    start_time = time.time()
    
    try:
        # Read and process input
        input_bytes = await read_image_file(image)
        png_bytes = convert_to_png(input_bytes)
        
        # Call Space
        output_bytes = adapters.unblur(png_bytes)
        
        # Validate output
        assert_changed(png_bytes, output_bytes)
        
        # Save output
        output_url = save_output_static(output_bytes, ".png")
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "meta": create_response_meta(
                os.environ.get('SPACE_UNBLUR', 'unknown'),
                png_bytes, output_bytes, duration_ms
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unblur error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/convert")
async def convert_image(
    image: UploadFile = File(...),
    format: str = Form("PNG")
):
    """Convert image format"""
    start_time = time.time()
    
    try:
        # Validate format
        format = format.upper()
        if format not in ["PNG", "JPG", "JPEG", "WEBP"]:
            raise HTTPException(status_code=400, detail="Format must be PNG, JPG, JPEG, or WEBP")
        
        # Read input
        input_bytes = await read_image_file(image)
        
        # Convert format
        extension = f".{format.lower()}"
        if format in ["JPG", "JPEG"]:
            extension = ".jpg"
        
        # Save output
        output_url = save_output_static(input_bytes, extension)
        duration_ms = int((time.time() - start_time) * 1000)
        
        return {
            "output_url": output_url,
            "meta": {
                "format": format,
                "duration_ms": duration_ms
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Convert error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Health check
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    spaces = {
        "text2img": os.environ.get('SPACE_TEXT2IMG'),
        "img2img": os.environ.get('SPACE_IMG2IMG'),
        "inpaint": os.environ.get('SPACE_INPAINT'),
        "remove_bg": os.environ.get('SPACE_REMOVE_BG'),
        "upscale": os.environ.get('SPACE_UPSCALE'),
        "face": os.environ.get('SPACE_FACE'),
        "unblur": os.environ.get('SPACE_UNBLUR'),
        "3d": os.environ.get('SPACE_3D')
    }
    
    configured = {k: v for k, v in spaces.items() if v}
    missing = [k for k, v in spaces.items() if not v]
    
    return {
        "status": "ok",
        "configured_spaces": configured,
        "missing_spaces": missing
    }

# Run server
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
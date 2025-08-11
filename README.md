# ImageGene - HuggingFace Spaces Edition

AI-powered image generation platform using only HuggingFace Spaces via gradio_client.

## 🚀 Architecture

**Complete HuggingFace Spaces Migration (August 2025)**
- **FastAPI Framework** - Async performance with multipart/form-data handling
- **Gradio Client Integration** - Custom SpaceCaller wrapper with lazy initialization
- **Space Adapters** - Specialized adapters for each AI task
- **Enhanced Validation** - Strict output validation with 422 error responses
- **Comprehensive Testing** - Full smoke test suite for all endpoints

## 🔧 Setup

### 1. Configure HuggingFace Spaces

Add these environment variables to your Replit Secrets:

```bash
# Required Spaces (change to your preferred ones)
SPACE_TEXT2IMG=black-forest-labs/FLUX.1-schnell
SPACE_IMG2IMG=stabilityai/stable-diffusion-xl-base-1.0
SPACE_INPAINT=Sanster/Lama-Cleaner
SPACE_REMOVE_BG=schirrmacher/ormbg
SPACE_UPSCALE=akhaliq/Real-ESRGAN
SPACE_FACE=akhaliq/GFPGAN
SPACE_UNBLUR=sczhou/Real-ESRGAN
SPACE_3D=stabilityai/Stable-Diffusion-3D

# Application config
PUBLIC_BASE_URL=https://your-repl-domain.replit.app
```

### 2. Run the Application

```bash
# Production server (recommended)
python run_fastapi.py

# Or direct app run
python app.py
```

## 📡 API Endpoints

All endpoints accept `multipart/form-data` and return JSON with `output_url` and metadata.

### Image Generation
- `POST /api/generate` - Text to image
  - `prompt` (string): Text description
  - `tier` (string): "basic", "medium", "pro" (controls dimensions)

### Image Processing
- `POST /api/img2img` - Transform image with prompt
  - `image` (file): Input image
  - `prompt` (string): Transformation prompt
  - `strength` (float): 0.2-0.9, transformation strength

- `POST /api/inpaint` - Fill masked regions
  - `image` (file): Input image
  - `mask` (file): Mask image (white=edit, black=keep)
  - `prompt` (string): What to paint

- `POST /api/outpaint` - Extend image to larger canvas
  - `image` (file): Input image
  - `prompt` (string): What to paint in new areas
  - `target_width` (int, optional): New width
  - `target_height` (int, optional): New height

### Image Enhancement
- `POST /api/remove-bg` - Remove background
  - `image` (file): Input image

- `POST /api/upscale` - AI upscaling
  - `image` (file): Input image
  - `scale` (int): 2 or 4

- `POST /api/face-restore` - Enhance faces
  - `image` (file): Input image

- `POST /api/unblur` - Remove blur
  - `image` (file): Input image

### Utilities
- `POST /api/convert` - Convert image format
  - `image` (file): Input image
  - `format` (string): "PNG", "JPG", "WEBP"

- `GET /api/health` - Check configured Spaces

## 🧪 Testing

Run comprehensive tests against all endpoints:

```bash
# Test with local server
python tests/smoke.py --url http://localhost:5000

# Test with deployed app
python tests/smoke.py --url https://your-app.replit.app
```

## 🏗️ Architecture

### Core Components

- **`spaces/client.py`** - SpaceCaller wrapper for gradio_client
- **`spaces/adapters.py`** - Task-specific Space adapters  
- **`validators.py`** - Output validation (transparency, size, changes)
- **`storage.py`** - File management with UUID naming
- **`app.py`** - FastAPI application with all endpoints

### Space Discovery

The system automatically discovers each Space's API parameters:
- Lazy initialization of gradio_client connections
- Automatic parameter mapping for different Space schemas
- Graceful fallback when Spaces are sleeping/unavailable

### Validation System

Strict validation ensures AI operations work correctly:
- **Background Removal**: Validates transparency exists (≥1% alpha pixels)
- **Upscaling**: Confirms size increase with scale validation
- **Inpainting**: Checks masked regions changed appropriately
- **Change Detection**: Prevents "no change" outputs with 422 errors

## 🔄 Space Configuration

### Popular Alternatives

**Text-to-Image:**
- `black-forest-labs/FLUX.1-schnell` (fast, good quality)
- `stabilityai/stable-diffusion-3-medium-diffusers` (high quality)
- `runwayml/stable-diffusion-v1-5` (classic, reliable)

**Background Removal:**
- `schirrmacher/ormbg` (fast, accurate)
- `briaai/RMBG-1.4` (high quality)
- `kcoffeemug/realistic-bg-remover` (specialized)

**Upscaling:**
- `akhaliq/Real-ESRGAN` (best general purpose)
- `tencentarc/GFPGAN` (face-focused)
- `sczhou/Real-ESRGAN` (alternative implementation)

### Switching Spaces

Simply update environment variables - no code changes needed:

```bash
# Switch to different text-to-image Space
SPACE_TEXT2IMG=runwayml/stable-diffusion-v1-5
```

## 🚨 Error Handling

The system provides detailed error responses:

- **422 Unprocessable Entity**: Validation failed (no change detected, no transparency, etc.)
- **400 Bad Request**: Invalid parameters or file format
- **500 Internal Server Error**: Space unavailable or processing failed

## 📊 Response Format

All successful responses include:

```json
{
  "output_url": "https://your-app.replit.app/static/generated-uuid.png",
  "meta": {
    "space_id": "space-name",
    "input_sha256": "hash",
    "output_sha256": "hash", 
    "orig_w": 512,
    "orig_h": 512,
    "new_w": 1024,
    "new_h": 1024,
    "duration_ms": 5000
  }
}
```

## 🔐 Security

- Input validation for all file uploads (12MB limit)
- Content-type checking for images
- Secure file serving via FastAPI StaticFiles
- Environment variable isolation for API keys

## 🌐 Production Deployment

The system is production-ready:
- FastAPI with uvicorn for high performance
- Comprehensive error handling and logging
- Static file serving for generated images
- Health checks for monitoring
- Automatic Space discovery and fallbacks

For production deployment, ensure all `SPACE_*` environment variables are configured with your preferred HuggingFace Spaces.
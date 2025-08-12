# ImageGene

An advanced AI-powered image generation and transformation platform built with Flask and DeepInfra.

## Features

- **Text-to-Image Generation**: Create high-quality images using SDXL Turbo
- **AI Image Tools**: Background removal, upscaling, face restoration, and image transformation
- **DeepInfra Integration**: Unified provider architecture for reliable AI processing
- **User Authentication**: Secure authentication with sukusuku.ai integration
- **Credit System**: Fair usage tracking with real-time balance management
- **Professional UI**: Modern, responsive design with Tailwind CSS

## Quick Start

### 1. Setup Environment

```bash
# Copy environment template
cp .env.template .env

# Run setup wizard
python scripts/setup_keys.py
```

### 2. Configure DeepInfra

You'll need:
- **DEEPINFRA_TOKEN**: Your DeepInfra API token
- **Model Endpoints**: Configure your DeepInfra model endpoints for AI tools

Get your DeepInfra API token from: https://deepinfra.com/dash/api_keys

### 3. Test Configuration

```bash
# Test your setup
python scripts/test_deepinfra.py
```

### 4. Run Application

```bash
# Start the server
python main.py
```

The application will be available at: http://localhost:5000

## Architecture

### DeepInfra-Only Design

ImageGene uses a unified DeepInfra architecture for all AI operations:

- **Image Generation**: SDXL Turbo via OpenAI-compatible endpoints
- **Background Removal**: RMBG models for precise background removal
- **AI Upscaling**: Real-ESRGAN for 2x/4x super-resolution
- **Face Restoration**: GFPGAN for face enhancement
- **Image Transformation**: SDXL for img2img with configurable modes

### Key Components

- `services/deepinfra_client.py` - Unified client for all DeepInfra operations
- `scripts/setup_keys.py` - Configuration wizard
- `scripts/test_deepinfra.py` - Configuration validation
- `app.py` - Main Flask application with API endpoints

## API Endpoints

### Image Generation
- `POST /generate` - Generate image from text prompt

### AI Tools
- `POST /api/remove-bg` - Remove background (2 credits)
- `POST /api/upscale` - AI upscaling (3-4 credits)
- `POST /api/transform` - Image transformation (4 credits)
- `POST /api/face-restore` - Face restoration (3 credits)
- `POST /api/convert` - Format conversion (free)

### System
- `GET /status` - System status and configuration
- `GET /api/user/credits` - User credit balance

## Credit Costs

- **Image Generation**: 2 credits
- **Remove Background**: 2 credits
- **AI Upscale 2x**: 3 credits
- **AI Upscale 4x**: 4 credits
- **Transform (img2img)**: 4 credits
- **Face Restore**: 3 credits
- **Format Convert**: Free

## Configuration

### Required Environment Variables

```bash
# DeepInfra Configuration
DEEPINFRA_TOKEN=your-deepinfra-token

# Model Configuration
SDXL_TURBO_ID=stabilityai/sdxl-turbo
TRANSFORM_MODE=turbo

# AI Tool Endpoints
RMBG_ENDPOINT=your-org/RMBG-1.4
ESRGAN_ENDPOINT=your-org/Real-ESRGAN-x4plus
GFPGAN_ENDPOINT=your-org/GFPGAN
```

### Optional Configuration

```bash
# Alternative SDXL endpoint for img2img
SDXL_IMG2IMG_ENDPOINT=stability-ai/sdxl

# Session secret
SESSION_SECRET=your-session-secret

# External integrations
PENORA_API_URL=https://penora-writer.replit.app
```

## Transform Modes

ImageGene supports two transform modes for img2img:

1. **Turbo Mode** (default): Uses OpenAI-compatible edits endpoint
2. **Native Mode**: Uses native SDXL inference for more control

Set `TRANSFORM_MODE=turbo` or `TRANSFORM_MODE=sdxl_native` in your environment.

## Troubleshooting

### Configuration Issues

1. **Missing DEEPINFRA_TOKEN**:
   ```bash
   python scripts/setup_keys.py
   ```

2. **Tool endpoints not working**:
   - Verify your DeepInfra model endpoints are deployed
   - Check endpoint URLs in environment variables
   - Test with: `python scripts/test_deepinfra.py`

3. **Transform mode errors**:
   - If SDXL Turbo doesn't support img2img, set `TRANSFORM_MODE=sdxl_native`
   - Configure `SDXL_IMG2IMG_ENDPOINT` for native mode

### Error Messages

- **"RMBG_ENDPOINT not configured"**: Set up background removal endpoint
- **"ESRGAN_ENDPOINT not configured"**: Set up upscaling endpoint  
- **"GFPGAN_ENDPOINT not configured"**: Set up face restoration endpoint
- **"Transform mode not supported"**: Switch to native mode

## Development

### Setup Development Environment

```bash
# Install dependencies
pip install -r requirements.txt

# Set up pre-commit hooks (optional)
pre-commit install

# Run tests
python scripts/test_deepinfra.py
```

### Project Structure

```
ImageGene/
├── services/
│   ├── deepinfra_client.py    # DeepInfra API client
│   └── io.py                  # File I/O utilities
├── scripts/
│   ├── setup_keys.py          # Setup wizard
│   └── test_deepinfra.py      # Configuration tests
├── templates/                 # Jinja2 templates
├── static/                    # CSS, JS, images
├── app.py                     # Main Flask application
├── main.py                    # Application entry point
└── replit.md                  # Project documentation
```

## Deployment

ImageGene is optimized for Replit deployment:

1. **Fork this Repl**
2. **Set up secrets** in Replit's Secrets tab:
   - `DEEPINFRA_TOKEN`
   - `RMBG_ENDPOINT`
   - `ESRGAN_ENDPOINT`
   - `GFPGAN_ENDPOINT`
3. **Run the application** - it will start automatically

For other platforms, ensure you have Python 3.11+ and configure environment variables accordingly.

## Support

For issues or questions:

1. Check the troubleshooting section above
2. Run `python scripts/test_deepinfra.py` for diagnostics
3. Verify your DeepInfra configuration and model deployments
4. Check the application logs for detailed error messages

## License

This project is licensed under the MIT License. See LICENSE file for details.
# Overview

ImageGene is a simplified Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API. The application focuses on ease of use without authentication requirements, allowing anyone to generate images for posters, thumbnails, concept art, and creative projects. It features a clean single-page interface with real-time generation, creative type selection, and professional styling. The project's vision is to provide seamless AI image generation with integrated editing tools, credit management, and professional design, aiming for broad market adoption in creative fields.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.

# System Architecture

## Frontend Architecture
- **Authenticated Application**: Built with vanilla JavaScript and Tailwind CSS for a responsive, modern design.
- **Template Engine**: Jinja2 templating is used with user context and authentication state.
- **User Interface**: Features a professional header with credit display, user menu, and seamless navigation.
- **Authentication Integration**: Token-based authentication with `sukusuku.ai`, including automatic redirects for login/logout.
- **Real-Time Updates**: Credit balance updates, user session management, and seamless app switching.
- **Enhanced UX**: Professional loading states, credit purchase integration, and user profile access.
- **Canvas Composition System**: HTML5 Canvas for author photo overlay composition with real-time preview, position, size, and opacity controls. Dual integration for text-to-image and image-to-image workflows.

## Backend Architecture
- **Framework**: Flask, utilizing a shared authentication system matching Penora.
- **Modular Design**: Clean service separation with specialized modules:
  - `bg_remove.py`: Background removal.
  - `paint.py`: Image painting (img2img, inpaint, outpaint).
  - `face_restore.py`: Face enhancement.
  - `upscale.py`: AI upscaling.
  - `fileio.py`: Centralized file validation, conversion, and metadata.
- **Provider Abstraction**: A clean wrapper layer for AI services (DeepInfra, HuggingFace).
- **Authentication**: JWT token validation, session management, and `sukusuku.ai` API integration.
- **Credit System**: Real-time credit checking, deduction, and balance synchronization, mirroring Penora's credit structure with transaction history and Razorpay integration.
- **Security**: Protected routes, token validation, and proper session handling.
- **File Handling**: Static file serving for generated images with secure download endpoints.
- **Image Processing**: Enhanced background removal with U2Net (local and fallback to external APIs) and advanced post-processing. Comprehensive image validation, hash verification, and dimension tracking.

## API Integration Strategy
- **Image Generation**: DeepInfra Stable Diffusion 3.5 Medium API using OpenAI-compatible endpoints.
- **Background Removal**: HuggingFace BiRefNet/MODNet endpoints with robust alpha channel handling; includes a local U2Net model as a primary provider with external API fallback.
- **AI Upscaling**: HuggingFace Inference Endpoints for Real-ESRGAN (2x/4x super-resolution) and SwinIR; includes GFPGAN for face enhancement.
- **Image Painting**: DeepInfra SD3.5 for img2img transformation, inpainting, and outpainting.
- **Request Management**: RESTful endpoints supporting multipart/form-data, comprehensive validation, and error handling.
- **Parameter Control**: Support for advanced generation parameters (guidance scale, steps, negative prompts, seeds) and processing options.
- **Health Monitoring**: Real-time endpoint status checking and provider availability validation.

## Data Flow Design
- **Stateless Operations**: Each generation request is independent, with parameters passed via JSON.
- **Image Storage**: Generated images are saved locally in a static directory with UUID-based naming.
- **Credit System**: Session-based credit tracking with real-time updates and synchronization with Penora's credit system.
- **History Management**: Client-side storage with server-side image persistence.

## Security Considerations
- **Environment Variables**: API tokens are stored securely in environment configuration.
- **File Access Control**: Secure file serving using Flask's `send_from_directory`.
- **Input Validation**: Server-side validation for all user inputs and parameters.
- **Session Security**: Configurable session secret for production deployment.

# External Dependencies

## Core Framework Dependencies
- **Flask**: Web framework.
- **Werkzeug**: WSGI utilities (e.g., ProxyFix).
- **python-dotenv**: Environment variable management.

## AI/ML Services
- **DeepInfra API**: Primary service for Stable Diffusion 3.5 Medium image generation (OpenAI-compatible endpoints).
- **HuggingFace Inference Endpoints**: For AI upscaling (Real-ESRGAN, SwinIR), face restoration (GFPGAN), and background removal (BiRefNet/MODNet).
- **Model Endpoints**: `stabilityai/sd3.5-medium`, custom HuggingFace endpoints for Real-ESRGAN, SwinIR, and GFPGAN.
- **PyTorch**: Used for local U2Net background removal model.

## Frontend Libraries
- **Tailwind CSS**: Utility-first CSS framework (CDN).
- **Feather Icons**: Icon library.
- **Vanilla JavaScript**: For client-side interactivity.

## Development Tools
- **Logging**: Python's built-in logging.
- **UUID**: For unique identifiers.
- **Base64**: For image data encoding/decoding.
- **Requests**: HTTP client for API communications.

## Infrastructure Requirements
- **File System**: Local storage for generated images.
- **Environment**: Python 3.11+.
- **Network**: HTTPS-capable hosting.
- **Razorpay**: For credit purchase payment processing.
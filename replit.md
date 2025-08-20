# Overview

ImageGene is a Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API, now fully integrated with SukuSuku.ai authentication and real-time Penora project fetching. The application features a complete KU coins credit system replacing all previous "credits" references, allowing users to generate images for posters, thumbnails, concept art, and creative projects. It maintains a professional Penora-inspired dark theme with seamless integration to the broader SukuSuku.ai ecosystem, including real-time project synchronization and cross-app authentication.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.
Color Scheme: Permanent dark Penora theme with #0B0B0D background, #f5f5f7 text, #141416 cards/sections with rounded corners and soft shadows, Penora red (#E11D48) accents, and #2c2c2e borders. NO LIGHT THEME - removed all theme toggle functionality and buttons. App enforces dark theme permanently via JavaScript and CSS.

# System Architecture

## Frontend Architecture
- **Frameworks/Libraries**: Vanilla JavaScript and Tailwind CSS for a responsive, modern design. Jinja2 templating is used for dynamic content.
- **User Interface**: Features a professional header with credit display, user menu, and seamless navigation.
- **Authentication**: Token-based authentication integrated with `sukusuku.ai`, including automatic redirects for login/logout and real-time user data display.
- **Design System**: Features a permanent Penora-inspired dark theme with professional color palette (Penora red #E11D48 accent, #0B0B0D background, #f5f5f7 text) matching minimalist design principles. Typography uses the Inter font family. Theme toggle functionality completely removed - app uses ONLY dark theme.

## Backend Architecture
- **Framework**: Flask, leveraging a shared authentication system compatible with Penora.
- **Modular Design**: Employs a clean service separation into specialized modules:
    - `bg_remove.py`: Handles background removal.
    - `paint.py`: Manages image painting (img2img, inpaint, outpaint).
    - `face_restore.py`: Addresses face enhancement.
    - `upscale.py`: Manages AI upscaling.
    - `fileio.py`: Centralizes file validation, conversion, and metadata handling.
- **Provider Abstraction**: A clean wrapper layer for AI services (DeepInfra, HuggingFace) allows for easy switching.
- **Authentication**: JWT token validation, session management, and `sukusuku.ai` API integration.
- **KU Coins System**: Complete KU coins integration replacing all "credits" references. Real-time KU coin balance checking, deduction, and synchronization with Penora's architecture, including KU coin packages and Razorpay integration.
- **Penora Integration**: Real-time project fetching from production Penora API (https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev) with cross-app authentication and user project synchronization.
- **Security**: Implements protected routes, token validation, and proper session handling.
- **File Handling**: Static file serving for generated images with secure download endpoints.

## AI Functionality
- **Image Generation**: Uses DeepInfra Stable Diffusion 3.5 Medium API for text-to-image conversion.
- **Background Removal**: Utilizes local U2Net model primarily, with fallback to HuggingFace endpoints (BiRefNet/MODNet) for robust performance and smooth edge detection.
- **AI Upscaling**: Integrates Real-ESRGAN and SwinIR via HuggingFace Inference Endpoints for 2x/4x super-resolution.
- **Face Enhancement**: Incorporates GFPGAN via HuggingFace for face restoration.
- **Image Painting**: Leverages DeepInfra SD3.5 for img2img transformation, inpainting with masks, and outpainting. Local Stable Diffusion img2img (diffusers library) is also integrated for professional quality transformations, including negative prompts and guidance scale control.
- **API Integration Strategy**: RESTful endpoints with multipart/form-data support, comprehensive validation, and error handling. Supports advanced generation parameters.
- **Data Flow**: Operations are stateless; images are stored locally with UUID-based naming. Credit tracking is session-based.
- **Security**: API tokens are stored in environment variables, with secure file serving and server-side input validation.

# External Dependencies

## Core Framework Dependencies
- **Flask**: Web framework.
- **Werkzeug**: WSGI utilities.
- **python-dotenv**: Environment variable management.

## AI/ML Services
- **DeepInfra API**: Primary service for Stable Diffusion 3.5 Medium image generation (OpenAI-compatible endpoints).
- **HuggingFace Inference Endpoints**: Provides production AI upscaling (Real-ESRGAN, SwinIR) and face restoration (GFPGAN).
- **Local Models**: U2Net for background removal and official diffusers library for local Stable Diffusion img2img.
- **Model Endpoints**: `stabilityai/sd3.5-medium` and custom HuggingFace endpoints for AI models.

## Frontend Libraries
- **Tailwind CSS**: Utility-first CSS framework (CDN).
- **Feather Icons**: Icon library.

## Infrastructure Requirements
- **File System**: Local storage for generated images.
- **Environment**: Python 3.11+ runtime.
- **Network**: HTTPS-capable hosting.

## Other Libraries
- **torch, torchvision, scikit-image**: For local U2Net and diffusers processing.
- **Requests**: HTTP client for API communication.
- **Razorpay**: For credit purchase processing.
- **UUID**: For unique file naming.
- **Base64**: For image data encoding/decoding.
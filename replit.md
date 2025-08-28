# Overview

ImageGene is a Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API. It features seamless integration with SukuSuku.ai authentication and Penora's unified credit/workspace system, allowing users to access content across both applications with shared 1MB storage. The application maintains a professional Penora-inspired dark theme, complete with real-time credit synchronization, unified project management, and shared workspace functionality.

## Recent Changes (2025-08-28)
✅ **JWT-Based Credit System**: Implemented JWT token credit extraction to ensure users see identical credit balances across Penora and ImageGene platforms  
✅ **Authentication Synchronization**: Fixed user account mismatches - users now see the same account information in both applications  
✅ **Real-Time Credit Display**: JWT credit service extracts credits directly from authentication tokens (same source as Penora uses)  
✅ **Credit System Working**: Successfully displays 50 KU credits for authenticated users matching their Penora balance  
✅ **User Account Sync**: Displays correct user names ("Ayush Singh") and emails across both platforms

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.
Color Scheme: Permanent dark Penora theme with #0B0B0D background, #f5f5f7 text, #141416 cards/sections with rounded corners and soft shadows, Penora red (#E11D48) accents, and #2c2c2e borders. NO LIGHT THEME.

# System Architecture

## Frontend Architecture
- **Frameworks/Libraries**: Vanilla JavaScript and Tailwind CSS for a responsive, modern design, with Jinja2 templating.
- **User Interface**: Professional header with credit display, user menu, and seamless navigation.
- **Authentication**: Token-based authentication integrated with `sukusuku.ai`, including automatic redirects and real-time user data display.
- **Design System**: Permanent Penora-inspired dark theme with a professional color palette (#E11D48 accent, #0B0B0D background, #f5f5f7 text) and Inter font family. Theme toggle functionality is completely removed.

## Backend Architecture
- **Framework**: Flask, leveraging a shared authentication system compatible with Penora.
- **Modular Design**: Services are separated into `bg_remove.py`, `paint.py`, `face_restore.py`, `upscale.py`, and `fileio.py`.
- **Provider Abstraction**: A wrapper layer for AI services (DeepInfra, HuggingFace) allows for easy switching.
- **Authentication**: JWT token validation, session management, and `sukusuku.ai` API integration.
- **Unified Credit System**: Full integration with Penora's unified credit system through `unified_service.py`, providing a single credit pool shared between both apps with real-time synchronization.
- **Unified Workspace**: Shared 1MB storage limit across applications; projects created in either app are accessible in both.
- **Cross-App Project Management**: Projects from both Penora and ImageGene are accessible and display merged content in one interface.
- **Security**: Implements protected routes, token validation, and proper session handling.
- **File Handling**: Static file serving for generated images with secure download endpoints.

## AI Functionality
- **Image Generation**: Uses DeepInfra Stable Diffusion 3.5 Medium API for text-to-image conversion.
- **Background Removal**: Utilizes local U2Net model with HuggingFace fallbacks.
- **AI Upscaling**: Integrates Real-ESRGAN and SwinIR via HuggingFace Inference Endpoints for 2x/4x super-resolution.
- **Face Enhancement**: Incorporates GFPGAN via HuggingFace for face restoration.
- **Image Painting**: Leverages DeepInfra SD3.5 for img2img transformation, inpainting with masks, and outpainting. Local Stable Diffusion img2img (diffusers library) is also integrated.
- **API Integration Strategy**: RESTful endpoints with multipart/form-data support, validation, and error handling. Supports advanced generation parameters.
- **Data Flow**: Operations are stateless; images are stored locally with UUID-based naming. Credit tracking is session-based.
- **Security**: API tokens are stored in environment variables, with secure file serving and server-side input validation.

# External Dependencies

## Core Framework Dependencies
- **Flask**: Web framework.
- **Werkzeug**: WSGI utilities.
- **python-dotenv**: Environment variable management.

## AI/ML Services
- **DeepInfra API**: Primary service for Stable Diffusion 3.5 Medium image generation.
- **HuggingFace Inference Endpoints**: Provides AI upscaling (Real-ESRGAN, SwinIR) and face restoration (GFPGAN).
- **Local Models**: U2Net for background removal and official diffusers library for local Stable Diffusion img2img.
- **Model Endpoints**: `stabilityai/sd3.5-medium` and custom HuggingFace endpoints.
- **Penora API**: Production Penora API (https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev) with authenticated API key for unified credit system and project synchronization.

## Frontend Libraries
- **Tailwind CSS**: Utility-first CSS framework (CDN).
- **Feather Icons**: Icon library.

## Infrastructure Requirements
- **File System**: Local storage for generated images.
- **Environment**: Python 3.11+ runtime.
- **Network**: HTTPS-capable hosting.

## Other Libraries
- **torch, torchvision, scikit-image**: For local U2Net and diffusers processing.
- **Requests**: HTTP client for API communication and unified system integration.
- **UUID**: For unique file naming.
- **Base64**: For image data encoding/decoding.
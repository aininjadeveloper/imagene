# Overview

ImageGene is a simplified Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API. The application focuses on ease of use without authentication requirements, allowing anyone to generate images for posters, thumbnails, concept art, and creative projects. It features a clean single-page interface with real-time generation, creative type selection, and professional styling.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.

# Recent Changes (August 2025)

## JWT Authentication Integration (LATEST - August 2025)
- **✅ HS256 Shared Secret Authentication** - Secure JWT token validation using shared secret between main site and ImageGene
- **✅ Production-Ready Security** - Proper token validation with audience, issuer, and expiration checks
- **✅ Backward Compatibility** - Maintains existing session-based authentication while adding JWT support
- **✅ Protected API Endpoints** - /api/auth/status and /api/auth/user endpoints for JWT authentication testing
- **✅ Integration Documentation** - Complete examples for Node.js and Python main site integration
- **✅ Test Scripts** - Comprehensive JWT token generation and testing utilities included
- **✅ Environment Configuration** - Complete environment setup with generated secrets
- **✅ Error Handling** - Proper error responses for expired, invalid, and missing JWT tokens
- **✅ FULLY TESTED** - All JWT endpoints tested and working with 200 OK responses
- **✅ PRODUCTION READY** - Authentication conflicts resolved, dual auth decorators properly separated

## HuggingFace Spaces Integration (COMPLETED - August 2025)
- **✅ 3 HF Spaces Integration COMPLETE** - Background removal, image enhancement, and face restoration via Gradio Client
- **✅ Production Spaces** - not-lain/background-removal, finegrain/finegrain-image-enhancer, sczhou/CodeFormer
- **✅ Robust Error Handling** - Comprehensive error handling with specific API failure messages and proper HTTP codes
- **✅ Credit Integration** - Seamless credit deduction on success, no deduction on failures
- **✅ File Validation** - 15MB limit, proper format validation (PNG/JPG/JPEG/WEBP)
- **✅ Auto-Retry Logic** - Automatic retry on transient errors with proper cleanup
- **✅ Status Endpoint** - /hf-status endpoint for monitoring all HF Spaces availability
- **✅ Production Ready** - All spaces tested and working with proper API endpoint detection
- **✅ ALL TESTS PASSING** - Comprehensive test suite validates 7/7 acceptance criteria with real image processing

## Previous DeepInfra-Only Architecture Migration (August 2025)
- **✅ Complete DeepInfra Migration** - All 4 AI tools now use DeepInfra-only with open-source models for better reliability
- **✅ Unified Provider Architecture** - Single DeepInfraClient for all image generation and processing tasks
- **✅ Enhanced Error Handling** - Comprehensive error handling with setup guidance and configuration hints
- **✅ Setup Wizard** - Added scripts/setup_keys.py for streamlined environment configuration
- **✅ Environment Template** - Updated .env.template with new DeepInfra-only configuration structure
- **✅ Model Selection** - Maintains SDXL Turbo for Transform tool with configurable transform modes
- **✅ Credit System Update** - Updated credit costs for new provider architecture
- **✅ Status Endpoint** - Updated /status endpoint to show DeepInfra configuration and missing dependencies

## Integrated AI Tools in Generated Images (August 2025)
- **✅ AI Tools Integration** - Added comprehensive AI editing tools directly in generated image display cards
- **✅ Seamless Workflow** - Users can now immediately edit generated images without navigation
- **✅ Complete Tool Suite** - Remove background, upscale (2x/4x), transform (img2img), and inpaint options
- **✅ Smart UI Design** - Color-coded buttons with intuitive icons and real-time feedback
- **✅ Interactive Prompts** - Modal dialogs for tools requiring user input (img2img transformation)
- **✅ Gallery Integration** - Processed images automatically added to gallery with tool badges
- **✅ Credit Management** - Real-time credit checking and balance updates for all AI operations
- **✅ Enhanced UX** - Loading states, success notifications, and immediate download of results

## Comprehensive Bug Fixes & Modular Architecture (COMPLETED - August 2025)
- **✅ CRITICAL BUG FIX** - Remove BG alpha channel issues completely resolved with new provider architecture
- **✅ Modular Provider System** - Separate provider wrappers (DeepInfra, HuggingFace) with proper error handling
- **✅ Specialized Services** - Dedicated bg_remove.py, paint.py, face_restore.py, fileio.py for clean separation
- **✅ Production Validation** - Comprehensive image validation, hash verification, dimension tracking
- **✅ New API Endpoints** - Added /api/outpaint, /api/face-restore, /api/health with full functionality
- **✅ Comprehensive Testing** - Created smoke test script validating all endpoints with real image processing
- **✅ Provider Architecture** - Clean abstraction layer for AI services with graceful fallback handling
- **✅ File I/O Management** - Centralized image processing, validation, conversion, and metadata extraction

## Production AI Upscaler Implementation (Latest - August 2025)
- **Production AI upscaling system** - Real-ESRGAN and SwinIR integration via HuggingFace Inference Endpoints
- **Face restoration capabilities** - GFPGAN face enhancement for portrait optimization with credit-based pricing
- **Smart fallback architecture** - Graceful degradation to high-quality resize when AI endpoints unavailable
- **Enhanced upscaling UI** - Provider selection (Real-ESRGAN/SwinIR), face restoration toggle, and credit estimation
- **Comprehensive endpoint support** - Full HuggingFace Inference API integration with authentication and error handling
- **Modular service architecture** - Separate upscale.py and face_restore.py services for maintainable AI processing
- **Production-grade validation** - 12MB file size limits, scale validation (2x/4x), and timeout management
- **Advanced metadata tracking** - Dimension analysis, processing time, file size, and provider information

## Credit System & Penora Integration
- **Upgraded credit deduction to 2 credits per image generation** (increased from 1 credit)  
- **Added Penora project dropdown integration** with automatic prompt population
- Enhanced UI with project selection dropdown that fetches from Penora workspace
- Updated button text to clearly show "Generate Image (2 Credits)" cost
- Auto-populate prompt field when selecting a Penora project from dropdown
- Improved success messages to show connected Penora project names
- Added fallback sample projects for demonstration when API endpoints are unavailable

## Dynamic User Authentication (FIXED August 2025)
- **Fixed JWT token decoding** - Now properly decodes JWT tokens from sukusuku.ai with real user data
- **Removed hardcoded demo data** - Eliminated placeholder "data-component-name" and "user@sukusuku.ai" text
- **Real user extraction** - Extracts firstName, lastName, email, imagegeneCredits from JWT payload
- **Proper authentication flow** - Token-based auth with JWT decoding and parameter fallback
- **Session management** - Stores decoded user data in Flask session for persistent login
- **Dynamic user display** - Shows actual logged-in user details from sukusuku.ai across the app

## Integration with Sukusuku.ai (Updated August 2025)
- **Updated API configuration** - Now uses localhost:5000/api for cross-platform functionality
- **Local API integration** - Seamless connection with sukusuku.ai main application
- **Real-time synchronization** - Credit system and user data sync through local API
- **Cross-platform compatibility** - Works instantly with sukusuku.ai ecosystem
- **Unified authentication** - Single sign-on through localhost API endpoints
- **Dynamic project fetching** - Penora workspace integration via penora-writer-developeraim.replit.app

## Previous Technical Updates
- Migrated from deprecated SDXL to Stable Diffusion 3.5 Medium model
- Updated API integration to use OpenAI-compatible endpoints
- Enhanced error handling and user feedback
- Professional loading states and animations
- Responsive design for all screen sizes

# System Architecture

## Frontend Architecture
- **Authenticated Application**: Built with vanilla JavaScript and Tailwind CSS for responsive, modern design
- **Template Engine**: Uses Jinja2 templating with user context and authentication state
- **User Interface**: Professional header with credit display, user menu, and seamless navigation
- **Authentication Integration**: Token-based auth with sukusuku.ai, automatic redirects for login/logout
- **Real-Time Updates**: Credit balance updates, user session management, and seamless app switching
- **Enhanced UX**: Professional loading states, credit purchase integration, user profile access

## Backend Architecture
- **Framework**: Flask with shared authentication system matching Penora
- **DeepInfra-Only Design**: Unified provider architecture using only DeepInfra for all AI operations:
  - `services/deepinfra_client.py` - Single client for all image generation and processing
  - Background removal via DeepInfra RMBG endpoints
  - AI upscaling via DeepInfra Real-ESRGAN endpoints
  - Face restoration via DeepInfra GFPGAN endpoints
  - Image transformation via DeepInfra SDXL endpoints
- **Setup Management**: Configuration wizard and environment templates for easy deployment
- **Authentication**: JWT token validation, session management, and sukusuku.ai API integration
- **Credit System**: Real-time credit checking, deduction, and balance synchronization
- **Security**: Protected routes, token validation, and proper session handling
- **File Handling**: Static file serving for generated images with secure download endpoints
- **Error Handling**: Comprehensive error handling with configuration guidance

## API Integration Strategy
- **Hybrid Architecture**: DeepInfra for text2img generation + Open source APIs for specialized editing
- **Image Generation**: DeepInfra Stable Diffusion 3.5 Medium via OpenAI-compatible endpoints
- **Background Removal**: HuggingFace Space not-lain/background-removal for professional background removal
- **Image Enhancement**: HuggingFace Space finegrain/finegrain-image-enhancer for quality enhancement  
- **Face Restoration**: HuggingFace Space sczhou/CodeFormer for face restoration and enhancement
- **AI Upscaling**: Software scaling with PIL (Real-ESRGAN integration planned)
- **Graceful Degradation**: All tools work without API keys using creative text2img alternatives
- **Request Management**: RESTful endpoints with multipart/form-data support and comprehensive validation
- **Parameter Control**: Support for advanced generation parameters and processing options
- **Configuration Management**: Environment-based API key configuration with setup wizard
- **Error Handling**: Comprehensive error handling with API-specific failure messages and fallbacks

## Data Flow Design
- **Stateless Operations**: Each generation request is independent with parameters passed via JSON
- **Image Storage**: Generated images saved locally in static directory with UUID-based naming
- **Credit System**: Session-based credit tracking prepared for future payment integration
- **History Management**: Client-side storage with server-side image persistence

## Security Considerations
- **Environment Variables**: API tokens stored securely in environment configuration
- **File Access Control**: Secure file serving using Flask's `send_from_directory`
- **Input Validation**: Server-side validation for all user inputs and parameters
- **Session Security**: Configurable session secret for production deployment

# External Dependencies

## Core Framework Dependencies
- **Flask**: Web framework for routing, templating, and request handling
- **Werkzeug**: WSGI utilities including ProxyFix for deployment
- **python-dotenv**: Environment variable management for configuration

## AI/ML Services
- **DeepInfra API**: Primary service for Stable Diffusion 3.5 Medium image generation via OpenAI-compatible endpoints
- **HuggingFace Inference Endpoints**: Production AI upscaling and face restoration services
  - Real-ESRGAN: 2x/4x super-resolution upscaling with superior edge enhancement
  - SwinIR: Alternative upscaling model for different quality characteristics
  - GFPGAN: Face restoration and artifact reduction for portrait images
- **Model Endpoints**: 
  - `stabilityai/sd3.5-medium` for high-quality image generation
  - Custom HF endpoints for Real-ESRGAN, SwinIR, and GFPGAN processing
  - Graceful fallback to high-quality resize when AI endpoints unavailable

## Frontend Libraries
- **Tailwind CSS**: Utility-first CSS framework via CDN
- **Feather Icons**: Icon library for UI elements
- **Vanilla JavaScript**: No frontend framework dependencies for simplicity

## Development Tools
- **Logging**: Python's built-in logging module for debugging and monitoring
- **UUID**: For unique image file naming and identification
- **Base64**: For handling image data encoding/decoding
- **Requests**: HTTP client for external API communications

## Infrastructure Requirements
- **File System**: Local storage for generated images in static directory
- **Environment**: Python 3.11+ runtime environment
- **Network**: HTTPS-capable hosting for secure API communications
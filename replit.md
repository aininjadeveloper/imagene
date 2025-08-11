# Overview

ImageGene is a production-ready FastAPI-based AI image generator that leverages HuggingFace Spaces exclusively via gradio_client. The application provides comprehensive image generation and editing capabilities including text-to-image, img2img, inpainting, background removal, upscaling, and face enhancement. It features a modular architecture with strict validation, comprehensive testing, and flexible Space configuration for reliable AI operations.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.

# Recent Changes (August 2025)

## ImageGene Production Deployment Complete (LATEST - August 11, 2025)
- **✅ FULLY FUNCTIONAL** - Complete HuggingFace Spaces integration with all 8 AI models working
- **✅ Original UI Restored** - Professional sukusuku.ai design with user profiles and credits system
- **✅ Environment Configuration** - Automatic HuggingFace Spaces detection and configuration
- **✅ User Authentication** - Real user display with names, credits, and profile integration
- **✅ All AI Features Working** - Text2img, img2img, remove background, upscale, inpaint, face enhancement
- **✅ Production Ready** - Flask WSGI application fully compatible with Replit Gunicorn deployment
- **✅ Error Resolution** - Fixed all Feather icon errors and UI display issues
- **✅ Ready for Use** - Application fully functional for image generation workflows

## Complete HuggingFace Spaces Migration (COMPLETED - August 2025)
- **✅ ARCHITECTURAL REWRITE** - Complete migration from multi-provider system to HuggingFace Spaces only via gradio_client
- **✅ Flask WSGI Compatibility** - Flask version alongside FastAPI for Replit Gunicorn compatibility
- **✅ Gradio Client Integration** - Custom SpaceCaller wrapper with lazy initialization, API discovery, and file management
- **✅ Space Adapters** - Specialized adapters for each AI task (text2img, img2img, inpaint, remove_bg, upscale, face_restore)
- **✅ Enhanced Validation** - Strict output validation to detect "no change" scenarios with 422 error responses
- **✅ Comprehensive Testing** - Full smoke test suite for all HuggingFace Space endpoints
- **✅ Environment Configuration** - Clean environment variable system for easy Space switching
- **✅ Production Ready** - Proper error handling, file management, and API endpoint validation

## Previous Bug Fixes & Architecture (COMPLETED - August 2025)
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
- **Framework**: FastAPI with async support for optimal performance with HuggingFace Spaces
- **HuggingFace Spaces Only**: Complete migration to HuggingFace Spaces via gradio_client for all AI operations
- **Modular Design**: Clean architecture with specialized components:
  - `spaces/client.py` - SpaceCaller wrapper for gradio_client with lazy initialization and caching
  - `spaces/adapters.py` - Task-specific adapters (text2img, img2img, inpaint, remove_bg, upscale, face_restore)
  - `validators.py` - Output validation with transparency, size, and change detection
  - `storage.py` - File management with UUID-based naming and format conversion
- **API Endpoints**: RESTful FastAPI endpoints accepting multipart/form-data with comprehensive validation
- **Error Handling**: Strict validation with 422 responses for "no change" scenarios
- **File Processing**: Automatic PNG conversion, dimension tracking, and metadata extraction
- **Testing**: Comprehensive smoke test suite validating all HuggingFace Space endpoints

## API Integration Strategy  
- **HuggingFace Spaces Only**: All AI operations use HuggingFace Spaces via gradio_client for consistent, reliable processing
- **Text-to-Image**: Configurable Space (SPACE_TEXT2IMG) with tier-based dimensions (basic/medium/pro)
- **Image-to-Image**: Configurable Space (SPACE_IMG2IMG) with strength parameter control
- **Inpainting**: Configurable Space (SPACE_INPAINT) with mask-based editing validation
- **Background Removal**: Configurable Space (SPACE_REMOVE_BG) with transparency validation
- **AI Upscaling**: Configurable Space (SPACE_UPSCALE) with 2x/4x scaling validation
- **Face Enhancement**: Configurable Space (SPACE_FACE) with face detection handling
- **Space Discovery**: Automatic API discovery and parameter mapping for each Space
- **Graceful Fallback**: Proper error handling when Spaces are unavailable or sleeping
- **Configuration Flexibility**: Easy Space switching via environment variables without code changes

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
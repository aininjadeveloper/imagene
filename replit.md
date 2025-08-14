# Overview

ImageGene is a simplified Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API. The application focuses on ease of use without authentication requirements, allowing anyone to generate images for posters, thumbnails, concept art, and creative projects. It features a clean single-page interface with real-time generation, creative type selection, and professional styling.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.

# Recent Changes (August 2025)

## Author Photo Overlay Composer & Real-time Data Integration (LATEST - August 2025)
- **✅ HTML5 Canvas Composition System** - Added comprehensive author photo overlay composer to both Generate Image and AI Tools sections
- **✅ Real-time Canvas Preview** - Interactive preview with position, size, and opacity controls for professional photo composition
- **✅ Dual Integration** - Photo overlay functionality available in both text-to-image and image-to-image generation workflows
- **✅ Professional Output** - High-resolution canvas output with circular masking and automatic download functionality
- **✅ Real-time Penora Data** - Removed demo projects and integrated live Penora API for authentic user project data
- **✅ Enhanced Workspace** - Updated workspace to fetch real user statistics and project information from both Penora and ImageGene
- **✅ Seamless UI Integration** - Canvas composer integrates seamlessly with existing generation workflow and image display cards
- **✅ Advanced Controls** - Full positioning (5 options), size scaling (0.1-0.5), and opacity adjustment (0.3-1.0) controls
- **✅ Error Handling** - Comprehensive validation, notifications, and graceful fallback for overlay composition
- **✅ Cross-platform Compatibility** - Canvas system works across all modern browsers with automatic image format detection

## Enhanced Background Removal & Image Processing (August 2025)
- **✅ Smooth Edge Detection** - Fixed U2Net background removal with Gaussian smoothing and soft masking for professional-quality edges
- **✅ Multi-tier Fallback System** - U2Net → Rembg CV processing → External APIs for maximum reliability
- **✅ Improved Image-to-Image** - Enhanced transformation with stronger visual effects and overlay blending
- **✅ Format Conversion API** - Complete PNG/JPG/WEBP conversion with proper alpha channel handling
- **✅ Edge Quality Enhancement** - Advanced post-processing with morphological operations and gradient smoothing
- **✅ Robust Validation** - Smart change detection with automatic enhancement when transformations are too subtle
- **✅ Professional Output** - Anti-aliased masks and smooth transparency gradients for production-quality results

## U2Net Local Background Removal Integration (August 2025)
- **✅ Local U2Net Model** - Integrated complete U2Net background removal model from user-provided files
- **✅ Hybrid Provider System** - Local U2Net as primary provider with fallback to external APIs
- **✅ Professional Architecture** - Comprehensive service layer with robust import handling and error management
- **✅ PyTorch Integration** - Added torch, torchvision, and scikit-image dependencies for local AI processing
- **✅ Model Management** - Automatic model loading with graceful degradation when pre-trained weights unavailable
- **✅ Performance Optimization** - CPU-optimized inference with proper tensor handling and memory management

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

## Penora Credit System Integration (LATEST - August 2025)
- **✅ Complete Penora Credit Architecture** - Implemented comprehensive credit management system matching Penora's exact structure
- **✅ Credit Packages** - 100, 250, 500, 1000 credits with Penora pricing (₹5.99 to ₹44.99) and discount tiers
- **✅ Transaction History** - Detailed logging of all credit usage, purchases, and additions with timestamps
- **✅ Account Dashboard** - Professional account page showing credit stats, transaction history, and storage info
- **✅ Razorpay Integration** - Full payment processing with Razorpay checkout for credit purchases
- **✅ Credit Service Layer** - Modular credit_service.py handling all credit operations, deductions, and additions
- **✅ Database Models** - Updated User and CreditTransaction models to match Penora's data structure
- **✅ Professional UI** - Penora-style pricing and account templates with responsive design
- **✅ Real-time Updates** - Session credit balance updates after purchases and usage
- **✅ API Endpoints** - /pricing, /account, /api/create-order, /api/verify-payment for complete credit management

## Sukusuku.ai Authentication Integration (UPDATED August 2025)
- **Real-time user data only** - Uses only authentic sukusuku.ai user information (user_id, username, email, credits)
- **No fallback data** - Removed all demo/placeholder users, enforces real sukusuku.ai authentication
- **Seamless integration** - Redirects to sukusuku.ai login when no valid session exists
- **Session-based storage** - Stores real user data in Flask session for persistent login
- **Automatic redirects** - Users without valid session are sent to sukusuku.ai for authentication
- **Clean parameter capture** - Direct authentication via sukusuku.ai redirect parameters only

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
- **Modular Design**: Clean service separation with specialized modules:
  - `bg_remove.py` - Background removal via HuggingFace endpoints
  - `paint.py` - Image painting (img2img, inpaint, outpaint) via DeepInfra
  - `face_restore.py` - Face enhancement via HuggingFace GFPGAN
  - `upscale.py` - AI upscaling via HuggingFace Real-ESRGAN/SwinIR
  - `fileio.py` - Centralized file validation, conversion, and metadata
- **Provider Abstraction**: Clean wrapper layer for AI services (DeepInfra, HuggingFace)
- **Authentication**: JWT token validation, session management, and sukusuku.ai API integration
- **Credit System**: Real-time credit checking, deduction, and balance synchronization
- **Security**: Protected routes, token validation, and proper session handling
- **File Handling**: Static file serving for generated images with secure download endpoints
- **Testing**: Comprehensive smoke test suite validating all functionality with real images

## API Integration Strategy
- **Image Generation**: DeepInfra Stable Diffusion 3.5 Medium API using OpenAI-compatible endpoints for superior text-to-image conversion
- **Background Removal**: HuggingFace BiRefNet/MODNet endpoints with proper alpha channel handling and transparency validation
- **AI Upscaling**: HuggingFace Inference Endpoints for Real-ESRGAN (2x/4x super-resolution) and SwinIR (alternative model)
- **Face Enhancement**: GFPGAN integration for face restoration and artifact reduction in portraits
- **Image Painting**: DeepInfra SD3.5 for img2img transformation, inpainting with masks, and outpainting with canvas expansion
- **Request Management**: RESTful endpoints with multipart/form-data support, comprehensive validation, and proper error handling
- **Parameter Control**: Support for advanced generation parameters (guidance scale, steps, negative prompts, seeds) and processing options
- **Provider Abstraction**: Clean wrapper layer allowing easy switching between AI service providers
- **Health Monitoring**: Real-time endpoint status checking and provider availability validation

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
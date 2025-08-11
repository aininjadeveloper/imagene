# Overview

ImageGene is a simplified Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API. The application focuses on ease of use without authentication requirements, allowing anyone to generate images for posters, thumbnails, concept art, and creative projects. It features a clean single-page interface with real-time generation, creative type selection, and professional styling.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.

# Recent Changes (August 2025)

## AI Processing Extensions (Latest - August 2025)
- **Implemented modular AI processing architecture** - Added providers/ and services/ directories for scalable AI operations
- **Extended with comprehensive image processing features** - Image-to-image transformation, inpainting, background removal, upscaling, format conversion
- **DeepInfra provider integration** - Added support for SDXL-Turbo and SDXL-Base models with different quality tiers
- **Hugging Face Endpoints support** - Generic provider for background removal, upscaling, and enhancement services
- **Professional AI Tools interface** - Created comprehensive tools.html with tabbed interface for all processing operations
- **Tier-based credit system** - Basic (2 credits), Medium (3 credits), Pro (5 credits) with quality/feature differences
- **Automatic watermarking** - Smart watermark application based on subscription tier (disabled for Pro users)
- **Multi-format support** - PNG, JPG, WEBP conversion with transparency handling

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
- **Modular Design**: Separation of concerns with `ImageService` and `AuthService` layers
- **Authentication**: JWT token validation, session management, and sukusuku.ai API integration
- **Credit System**: Real-time credit checking, deduction, and balance synchronization
- **Security**: Protected routes, token validation, and proper session handling
- **File Handling**: Static file serving for generated images with secure download endpoints

## API Integration Strategy
- **Image Generation**: DeepInfra Stable Diffusion 3.5 Medium API using OpenAI-compatible endpoints for superior text-to-image conversion
- **Image Enhancement**: Real-ESRGAN integration temporarily disabled (DeepInfra no longer supports this model)
- **Request Management**: RESTful endpoints for generation and download operations with proper error handling
- **Parameter Control**: Support for advanced generation parameters (guidance scale, steps, negative prompts, seeds)
- **Modern API Format**: Updated to use OpenAI-compatible API structure with base64 image responses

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
- **Real-ESRGAN**: Image upscaling service temporarily unavailable (DeepInfra deprecated this model)
- **Model Endpoints**: 
  - `stabilityai/sd3.5-medium` for high-quality image generation
  - Enhanced error handling for deprecated models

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
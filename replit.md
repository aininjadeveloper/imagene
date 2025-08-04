# Overview

ImageGene is a comprehensive Flask-based AI visual content generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API. The application now features a complete workflow from content creation to image generation, with file upload capabilities, AI text processing, workspace management, and Penora project integration. It includes a credit system (2 credits per image), user workspaces with auto-save functionality, and seamless authentication integration with sukusuku.ai.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.

# Recent Changes (August 2025)

## Complete Application Revamp (Latest - August 4, 2025)
- Implemented comprehensive homepage redesign with two main CTA buttons: "Start Writing" and "I Have My Project"
- Added file upload system supporting .txt, .docx, .pdf files with AI processing instructions
- Created instruction dropdown with three options: expand script, fine tune content, convert story to script
- Implemented 2 credits per image generation system with real-time credit display and deduction
- Converted "Chapters" concept to visual "Pages" for better user experience
- Added Penora project integration with search modal for existing workspace projects
- Created comprehensive user workspace with image history, favorites, bulk operations, and auto-save
- Implemented database models for Projects, ImageGenerations, and PenoraProjects
- Added workspace filtering (All, Recent, Favorites) and sorting capabilities
- Created download, re-generate, and favorite functionality for all generated images

## Manual Authentication System
- Replaced broken automatic detection with manual user detail entry form
- Created professional authentication interface matching ImageGene design
- Fixed "data-component-name" display issue by forcing manual user input
- Added seamless redirect flow to authentication form when no session exists

## Integration with Sukusuku.ai
- Implemented shared authentication system mirroring Penora's setup
- Added seamless token validation and user session management
- Integrated credit system with sukusuku.ai shared database
- Users can switch between Penora and ImageGene without re-login
- Added proper credit deduction and real-time credit display
- Redirect to sukusuku.ai for login/logout and credit purchases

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
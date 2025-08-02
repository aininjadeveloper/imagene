# Overview

ImageGene is a simplified Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API. The application focuses on ease of use without authentication requirements, allowing anyone to generate images for posters, thumbnails, concept art, and creative projects. It features a clean single-page interface with real-time generation, creative type selection, and professional styling.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.

# Recent Changes (August 2025)

## Simplified Application (Latest)
- Removed authentication system per user request
- Created streamlined single-page application without login requirements
- Simplified user interface focused on core image generation functionality
- Maintained professional styling and user experience
- Removed database dependencies and user management complexity

## Previous Technical Updates
- Migrated from deprecated SDXL to Stable Diffusion 3.5 Medium model
- Updated API integration to use OpenAI-compatible endpoints
- Enhanced error handling and user feedback
- Professional loading states and animations
- Responsive design for all screen sizes

# System Architecture

## Frontend Architecture
- **Single-Page Application**: Built with vanilla JavaScript and Tailwind CSS for responsive, modern design
- **Template Engine**: Uses Jinja2 templating with a base template structure for consistent UI
- **Component-Based UI**: Modular components including prompt input, visual style selector cards, advanced settings drawer, enhanced image gallery, statistics dashboard, and help modal
- **Client-Side Storage**: LocalStorage for maintaining generation history (last 10 items), user preferences, and theme settings
- **Real-Time Updates**: Asynchronous operations using fetch API for seamless user experience without page reloads
- **Enhanced UX**: Professional loading states, interactive example prompts, character counting, theme switching, and comprehensive help system

## Backend Architecture
- **Framework**: Flask with factory pattern for application creation
- **Modular Design**: Separation of concerns with dedicated service layer (`ImageService`) for external API interactions
- **Session Management**: Flask sessions for credit tracking and user state management
- **File Handling**: Static file serving for generated images with secure download endpoints
- **Error Handling**: Comprehensive error handling with JSON responses and logging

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
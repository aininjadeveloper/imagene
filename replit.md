# Overview

ImageGene is a Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API, now fully integrated with SukuSuku.ai authentication and unified Penora credit/workspace system. The application features seamless credit and project sharing between Penora and ImageGene through a unified API system, allowing users to access their content across both applications with a shared 1MB storage limit. It maintains a professional Penora-inspired dark theme with complete cross-app integration including real-time credit synchronization, unified project management, and shared workspace functionality.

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
- **Unified Credit System**: Complete integration with Penora's unified credit system through `unified_service.py`. Credits are shared between both apps with real-time synchronization. Users have a single credit pool that works across Penora and ImageGene with immediate balance updates.
- **Unified Workspace**: Shared 1MB storage limit across both applications. Projects from both Penora and ImageGene are accessible in either app. Users can save images to the unified workspace and access them from both platforms.
- **Cross-App Project Management**: Projects created in either app are accessible in both. Unified project codes work across platforms. Merged project display shows content from both applications in one interface.
- **Penora API Integration**: Uses production Penora API (https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev) for unified endpoints including `/api/unified/user-info`, `/api/unified/projects`, `/api/unified/deduct-credits`, and `/api/unified/save-project`.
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
- **Requests**: HTTP client for API communication and unified system integration.
- **Razorpay**: For credit purchase processing.
- **UUID**: For unique file naming.
- **Base64**: For image data encoding/decoding.

# Recent Changes (August 2025)

## Header Button Functionality Implementation
- **Date**: August 23, 2025
- **Changes Made**:
  - **Added User Dropdown Functionality**: Implemented `initializeUserMenu()` function across all templates for consistent dropdown behavior
  - **Standardized JavaScript Functions**: Unified user menu handling across workspace, account, and gallery pages
  - **Click Outside to Close**: Added proper event listeners to close dropdown menus when clicking outside
  - **Proper Initialization**: Added DOMContentLoaded event listeners to ensure header buttons work on page load
  - **KU Credits Button**: Confirmed pricing page redirect functionality works on all pages
  - **Cross-Page Consistency**: All templates now use the same approach for header button interactions
- **Impact**: All header buttons now have full interactive functionality with consistent behavior across the entire application

## Unified Header Implementation
- **Date**: August 23, 2025
- **Changes Made**:
  - **Consistent Header Design**: Standardized header across all pages (landing, index, workspace, account, gallery, tools) to use identical penora-nav styling
  - **Logo Standardization**: All pages now use "ImageGene by sukusuku.ai" format with consistent logo and typography
  - **Unified KU Coins Display**: Red button styling with consistent pricing page redirect functionality across all templates
  - **Standardized User Dropdown**: Uniform user menu structure with consistent dropdown items and styling
  - **Authentication Consistency**: Proper conditional rendering for authenticated/unauthenticated states on all pages
  - **Navigation Uniformity**: Removed page-specific navigation elements in favor of universal header design
- **Impact**: Complete visual consistency across the entire application with a single, professional header design that matches the provided mockup

## Enhanced Dark Mode Implementation
- **Date**: August 23, 2025
- **Changes Made**:
  - **Forced Dark Backgrounds**: Added comprehensive CSS overrides to eliminate all white backgrounds on AI Image Tools page
  - **Upload Area Dark Styling**: Implemented dark styling for upload dropzone with proper hover effects
  - **Tool Cards Dark Theme**: Applied consistent dark backgrounds to all AI tool cards
  - **Removed Inline Styles**: Cleaned up hardcoded light-mode inline styles and replaced with CSS-based dark mode
  - **Enhanced CSS Selectors**: Added powerful selectors to override any white/light background containers
  - **Improved Visual Consistency**: All feature cards, upload areas, and tool components now use #141416 background with #2c2c2e borders
- **Impact**: Complete dark mode implementation across AI Image Tools page with no light backgrounds visible

## Complete Dark Mode Implementation  
- **Date**: August 22, 2025
- **Changes Made**:
  - **Hard-Force Dark Mode**: Added script to immediately force dark class on HTML element at page load
  - **Comprehensive Dark Overrides**: Implemented global dark override styles covering all light backgrounds
  - **Complete UI Coverage**: Applied dark styling to uploader areas, feature cards, tool panels, and all form elements
  - **Enhanced Visual Consistency**: Ensured all elements use consistent dark palette (#0B0B0D background, #f5f5f7 text, #141416 cards, #2c2c2e borders)
  - **Improved User Experience**: Eliminated all white/light backgrounds and applied proper dark theme shadows
- **Impact**: AI Image Tools page now renders 100% in dark mode with complete visual consistency and no light background elements

## Complete Remove Background Feature Removal
- **Date**: August 22, 2025
- **Changes Made**:
  - **Feature Elimination**: Completely removed all Remove Background functionality from ImageGene
  - **API Cleanup**: Removed `/api/remove-bg` route and `do_remove_bg` function from services/router.py
  - **Provider Cleanup**: Removed `remove_bg` methods from DeepInfra, Spaces, and SimpleSpaces providers
  - **Template Cleanup**: Removed all Remove Background UI cards from studio.html, tools.html, index.html, and landing.html
  - **JavaScript Cleanup**: Removed all Remove Background handlers, endpoints, and credit cost mappings
  - **Simplified Descriptions**: Updated all template descriptions to remove background removal mentions
  - **App Focus**: Streamlined app to focus only on image generation, AI upscaling, and image-to-image transformation
- **Impact**: ImageGene now has a cleaner, more focused interface with only core AI image generation and enhancement tools. Remove Background feature cards and functionality completely eliminated across all templates and backend services.

## Complete KU Credit System Re-Implementation
- **Date**: August 22, 2025
- **Changes Made**:
  - **New KU Credit System**: Completely rebuilt credit system from scratch using `credit_system.py`
  - **Penora API Integration**: Full synchronization with Penora unified API endpoints for cross-app credit sharing
  - **Robust Fallback System**: 1000 KU default when Penora API is unavailable (502 errors)
  - **Real-time Synchronization**: Credits sync automatically across all ImageGene and Penora apps
  - **Enhanced API Endpoints**: New `/api/credits/sync` and updated `/api/user/credits-status` for real-time credit management
  - **Session Management**: Automatic credit sync on every authenticated request
  - **Template Consistency**: All templates now use `{{ user.credits if user.credits else 1000 }} KU` format
  - **Credit Operations**: Updated all image generation and tool operations to use new 3 KU pricing
- **Impact**: Credits now display the REAL Penora balance synchronously. When Penora API is available, shows actual user credits. When Penora is down, provides 1000 KU temporary credits for development. Full cross-app synchronization framework achieved.

## Previous Credit Display Consistency Fix
- **Date**: August 22, 2025 (Earlier)
- **Changes Made**: Fixed template-level credit display inconsistencies before implementing the complete system overhaul

## Enhanced Penora-Style Credit System Integration
- **Date**: August 21, 2025
- **Changes Made**:
  - **Enhanced User Model**: Added `total_purchased`, `total_used`, `plan_type`, `subscription_id`, and `plan_expires_at` fields to match Penora architecture
  - **Advanced Credit Analytics**: Implemented usage efficiency ratios, lifetime statistics, and comprehensive tracking
  - **Enhanced Transaction Logging**: Added IP address, user agent, session ID, and API source tracking for security and analytics
  - **Improved Credit Service**: Enhanced `credit_service.py` with Penora-style analytics and metadata tracking
  - **Expanded Credit Packages**: Added 6-tier pricing system (Starter, Basic, Popular, Pro, Enterprise, Mega) with feature descriptions
  - **Database Schema Updates**: Added all new Penora-style fields to support enhanced credit management
  - **Real-time Credit Tracking**: Improved session management and force-refresh capabilities for accurate balance display
- **Impact**: ImageGene now has a comprehensive enterprise-grade credit system matching Penora's advanced analytics and user management capabilities

## Unified Credit and Workspace Integration
- **Date**: August 20, 2025
- **Changes Made**:
  - Integrated `unified_service.py` for seamless credit and workspace sharing with Penora
  - Updated all credit checking and deduction to use unified API endpoints
  - Added unified project management endpoints (`/api/unified/projects`, `/api/unified/save-project`)
  - Implemented shared 1MB storage limit across both applications
  - Credit system now uses single pool shared between Penora and ImageGene
  - Users can access projects from both apps through unified workspace
  - Real-time credit synchronization ensures balance updates across both platforms
- **Impact**: Users now have seamless experience between Penora and ImageGene with shared credits and projects
# Overview

ImageGene is a simplified Flask-based AI image generator that creates high-quality images from text prompts using DeepInfra's Stable Diffusion 3.5 Medium API. The application focuses on ease of use without authentication requirements, allowing anyone to generate images for posters, thumbnails, concept art, and creative projects. It features a clean single-page interface with real-time generation, creative type selection, and professional styling. The project's vision is to provide a seamless, professional-grade AI image generation experience, integrating advanced AI tools directly into the workflow, similar to the design quality and user experience of the "Penora" application. It aims to offer a comprehensive suite of AI enhancement tools, a robust credit system, and seamless integration with the sukusuku.ai ecosystem.

# User Preferences

Preferred communication style: Simple, everyday language.
Design Quality: User wants the application to match the design quality of their "Penora" app with professional UI/UX.

# System Architecture

## Frontend Architecture
The frontend is built with vanilla JavaScript and Tailwind CSS, utilizing Jinja2 templating for dynamic content. It features an authenticated application with a professional header displaying credits and user menus. UI/UX decisions include a structured three-box layout for the landing page (My Workspace, Generate an Image, Image Tools), seamless navigation, quick actions, and integration of a canvas composer. The design emphasizes professional styling, responsive layouts, hover effects, and transitions, aiming for the aesthetic quality of the "Penora" app. AI editing tools are integrated directly into generated image display cards, with color-coded buttons, intuitive icons, and real-time feedback.

## Backend Architecture
The backend is a Flask-based application with a shared authentication system matching the Penora architecture. It employs a modular design with clean service separation for `bg_remove.py` (background removal), `paint.py` (image painting/transformation), `face_restore.py` (face enhancement), `upscale.py` (AI upscaling), and `fileio.py` (centralized file validation and conversion). A robust provider abstraction layer allows easy switching between AI service providers (DeepInfra, HuggingFace). Security is handled with JWT token validation, session management, and secure environment variable storage. A comprehensive credit management system, mirroring Penora's structure, handles real-time credit checking, deduction, and synchronization.

## API Integration Strategy
The application integrates with various AI services:
- **Image Generation**: DeepInfra Stable Diffusion 3.5 Medium API (OpenAI-compatible endpoints) for text-to-image and image painting (img2img, inpaint, outpaint).
- **Background Removal**: HuggingFace BiRefNet/MODNet endpoints with a multi-tier fallback system (including local U2Net model, Rembg CV, and external APIs).
- **AI Upscaling**: HuggingFace Inference Endpoints for Real-ESRGAN (2x/4x super-resolution) and SwinIR.
- **Face Enhancement**: HuggingFace GFPGAN for portrait optimization.
- **General Integration**: RESTful endpoints with comprehensive validation, parameter control for generation, and robust error handling.

## Data Flow Design
Operations are largely stateless, with generation requests passing parameters via JSON. Generated images are stored locally in a static directory with UUID-based naming. A session-based credit tracking system is integrated, and client-side storage is used for history management, with server-side image persistence.

# External Dependencies

## Core Framework Dependencies
- **Flask**: Main web framework.
- **Werkzeug**: WSGI utilities.
- **python-dotenv**: Environment variable management.

## AI/ML Services
- **DeepInfra API**: For Stable Diffusion 3.5 Medium image generation and painting.
- **HuggingFace Inference Endpoints**: For AI upscaling (Real-ESRGAN, SwinIR) and face restoration (GFPGAN).
- **U2Net Model**: Local integration for primary background removal.

## Frontend Libraries
- **Tailwind CSS**: Utility-first CSS framework.
- **Feather Icons**: Icon library.
- **Vanilla JavaScript**: For client-side interactivity.

## Payment Gateway
- **Razorpay**: For credit purchase processing.

## Authentication & User Data
- **SukuSuku.ai**: For user authentication, user data (user_id, username, email, credits), and project fetching (via penora-writer-developeraim.replit.app).
- **Local API Integration**: `localhost:5000/api` for real-time synchronization with sukusuku.ai main application.

## Other Libraries
- **torch, torchvision, scikit-image**: For local AI processing (U2Net).
- **Requests**: HTTP client for external API communications.
- **UUID**: For unique file naming.
- **Base64**: For image data encoding/decoding.
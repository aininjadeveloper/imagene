#!/usr/bin/env python3
"""
Production FastAPI server runner for ImageGene
Uses uvicorn for proper ASGI support
"""
import os
import uvicorn
from app import app

if __name__ == "__main__":
    # Get port from environment or default to 5000 for Replit compatibility
    port = int(os.environ.get("PORT", 5000))
    
    # Run with uvicorn for proper FastAPI support
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        reload=True,  # Enable auto-reload in development
        log_level="info"
    )
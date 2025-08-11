# Main entry point for ImageGene - Flask version for WSGI compatibility
from app_flask import app

# Export for Gunicorn
application = app

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting Flask server on port {port}...")
    print("API docs: http://localhost:5000/docs")
    print("Health check: http://localhost:5000/api/health")
    app.run(host="0.0.0.0", port=port, debug=True)
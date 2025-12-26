import os
from app import app

if __name__ == '__main__':
    # Run without debug reloader to keep a single stable process on Windows
    port = int(os.getenv('PORT', '5000'))
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)
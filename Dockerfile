FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY backend/ .

# Copy frontend into Flask static folder
COPY frontend/index.html ./static/index.html

# Serve frontend at root via Flask
RUN echo "from flask import send_from_directory\n\
from app import create_app, socketio\n\
import os\n\
\n\
app = create_app()\n\
\n\
@app.route('/')\n\
@app.route('/<path:path>')\n\
def serve_frontend(path=''):\n\
    return send_from_directory('static', 'index.html')\n\
\n\
if __name__ == '__main__':\n\
    socketio.run(app, host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))\n\
" > server.py

EXPOSE 8080

CMD ["python", "server.py"]

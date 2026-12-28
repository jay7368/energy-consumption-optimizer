from app import create_app
from app.extensions import socketio

app = create_app()

if __name__ == "__main__":
    # Local development only. Production uses Gunicorn (see render.yaml).
    socketio.run(app, host="127.0.0.1", port=8000, debug=app.config["DEBUG"])
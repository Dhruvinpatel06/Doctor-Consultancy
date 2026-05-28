"""
run.py
──────
Entry point for the Doctor Consulting System.

Start the server:
    python run.py

The server starts at http://127.0.0.1:5000
Health check:  GET http://127.0.0.1:5000/api/health
"""

from app import create_app
import config

app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=config.DEBUG,
    )

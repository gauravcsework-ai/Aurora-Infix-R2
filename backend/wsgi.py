from app import app
from flask import jsonify

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "running",
        "application": "Qwen3 Flask API",
        "message": "Backend is running successfully!",
        "endpoints": {
            "health": "/",
            "process": "/process"
        }
    })
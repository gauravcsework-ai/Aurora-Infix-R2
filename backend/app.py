from flask import Flask, request, jsonify
from flask_cors import CORS
from main import main

app = Flask(__name__)
CORS(app)

@app.route('/process', methods=['POST'])
def process_transcript():
    try:
        data = request.get_json()
        transcript = data.get('transcript')
        speak = data.get('speak', True)
        if not transcript:
            return jsonify({
                "error": "Transcript is required"
            }), 400
        result = main(transcript, speak=speak)
        return jsonify({
            "success": True,
            "result": result
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
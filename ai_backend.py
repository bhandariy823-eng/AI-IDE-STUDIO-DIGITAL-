import sys
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
# Enable CORS so your browser-based app.html file can communicate with this backend smoothly
CORS(app)

# The secure token that matches the default client expectation in your HTML file
SECURITY_PASSKEY = "my_private_secure_token_123"

@app.route('/api/generate', methods=['POST'])
def generate_code():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"status": "ERROR", "error": "Missing payload data"}), 400
        
        # 1. Security validation check
        user_key = data.get("api_key")
        if user_key != SECURITY_PASSKEY:
            return jsonify({"status": "ERROR", "error": "Unauthorized: Invalid Local Gateway Passkey"}), 403

        # 2. Extract configuration variables from the frontend request
        model_name = data.get("model", "qwen2.5-coder:1.5b")
        user_prompt = data.get("prompt", "")
        
        # 3. System instructions to guarantee the frontend receives clean code without markdown clutter
        system_instructions = (
            "You are an expert software engineering agent. Write a clean Python script based on requirements. "
            "Return ONLY the raw runnable code. Do not wrap code blocks in markdown or include backticks."
        )

        # 4. Structure payload mapping to talk directly to a local Ollama instance
        ollama_payload = {
            "model": model_name,
            "prompt": f"{system_instructions}\n\nRequirements:\n{user_prompt}",
            "stream": False
        }

        # 5. Route variables straight to the local machine's Ollama runner
        ollama_response = requests.post(
            "http://localhost:11434/api/generate", 
            json=ollama_payload,
            timeout=120
        )
        
        if ollama_response.status_code != 200:
            return jsonify({"status": "ERROR", "error": f"Ollama engine reported an internal fault (Status: {ollama_response.status_code})."}), 500
            
        response_data = ollama_response.json()
        ai_output = response_data.get("response", "# Error: No payload response synthesized by the local LLM.")

        # 6. Send the code back to the IDE interface
        return jsonify({
            "status": "SUCCESS",
            "output": ai_output
        })

    except requests.exceptions.ConnectionError:
        return jsonify({"status": "ERROR", "error": "Ollama service is offline. Please start Ollama on your system first."}), 500
    except Exception as e:
        return jsonify({"status": "ERROR", "error": str(e)}), 500

if __name__ == '__main__':
    print("==================================================================")
    print("🚀 Private AI Agent Gateway Online on http://localhost:5000")
    print("🔒 Point your app.html network configuration to this endpoint.")
    print("==================================================================")
    app.run(port=5000, debug=False)

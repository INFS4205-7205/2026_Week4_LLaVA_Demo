"""
LLaVA Instruction-Following Demo via Ollama
Run: python app.py
Requires: ollama running with `ollama pull llava` completed
"""

import base64
import json
from pathlib import Path

import requests
from flask import Flask, render_template, request, Response, stream_with_context

app = Flask(__name__)

OLLAMA_BASE = "http://localhost:11434"
MODEL = "llava-phi3"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.get_json()
    prompt = data.get("prompt", "")
    image_b64 = data.get("image", None)

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": True,
    }
    if image_b64:
        payload["images"] = [image_b64]

    def stream():
        try:
            url = f"{OLLAMA_BASE}/api/generate"
            print(f"[DEBUG] Calling {url} with model={MODEL}")
            resp = requests.post(
                url,
                json=payload,
                stream=True,
                timeout=120,
            )
            print(f"[DEBUG] Response status: {resp.status_code}")
            resp.raise_for_status()
            for line in resp.iter_lines():
                if line:
                    chunk = json.loads(line)
                    token = chunk.get("response", "")
                    done = chunk.get("done", False)
                    yield f"data: {json.dumps({'token': token, 'done': done})}\n\n"
        except requests.exceptions.ConnectionError:
            yield f"data: {json.dumps({'token': '⚠ Cannot connect to Ollama. Make sure it is running (ollama serve).', 'done': True})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'token': f'⚠ Error: {e}', 'done': True})}\n\n"

    return Response(stream_with_context(stream()), mimetype="text/event-stream")


@app.route("/api/models", methods=["GET"])
def list_models():
    try:
        resp = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=5)
        resp.raise_for_status()
        models = [m["name"] for m in resp.json().get("models", [])]
        return {"models": models, "ok": True}
    except Exception:
        return {"models": [], "ok": False}


if __name__ == "__main__":
    print("\n  LLaVA Demo → http://localhost:5001\n")
    app.run(host="0.0.0.0", port=5001, debug=True)

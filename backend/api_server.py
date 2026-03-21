"""
api_server.py
─────────────
Lightweight Flask API that bridges the frontend chat widget to the
GPT-4o-mini powered hydro_chat module.

Endpoints
---------
GET  /health          → {"status": "ok"}
POST /hydro/chat      → {"node_id": "...", "message": "..."} → {"reply": "...", "commands": [...]}
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from hydro_chat import handle_hydro_chat

app = Flask(__name__)
CORS(app)  # allow requests from the frontend dashboard (any origin)


# ── Health check ────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return jsonify({"status": "ok"})


# ── Chat endpoint ────────────────────────────────────────────────────────────

@app.post("/hydro/chat")
def hydro_chat():
    payload = request.get_json(silent=True) or {}

    node_id = payload.get("node_id", "node_02")
    message = payload.get("message", "").strip()

    if not message:
        return jsonify({"error": "message field is required"}), 400

    result = handle_hydro_chat(node_id, message)
    return jsonify(result)


# ── Standalone run (for testing only — use run_api_server() in production) ──

def run_api_server(host: str = "0.0.0.0", port: int = 8080):
    """Start the Flask server. Call this from a daemon thread inside main.py."""
    print(f"🌐 Flask API server started on http://{host}:{port}")
    # use_reloader=False is critical when running inside a thread
    app.run(host=host, port=port, use_reloader=False, threaded=True)


if __name__ == "__main__":
    run_api_server()

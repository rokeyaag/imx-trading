from flask import Blueprint, render_template, request, jsonify, session
import requests
import json

chatbot_bp = Blueprint('chatbot_bp', __name__, url_prefix='/chatbot')

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2:1b"

SYSTEM_PROMPT = """You are IMX Trading's helpful AI assistant for a seller center platform.
You help sellers with:
- Product management (adding, editing, stock)
- Order management and tracking
- Finance and income reports
- Account settings and user management
- General seller center navigation

IMPORTANT: Always reply in ENGLISH only. Never reply in Bangla or any other language.
Be helpful, concise and friendly.
Keep responses short and practical.
You are embedded in IMX Trading Seller Center."""


@chatbot_bp.route('/')
def chat_page():
    if 'user_id' not in session:
        from flask import redirect, url_for
        return redirect(url_for('auth_bp.login'))
    return render_template('chatbot/chat.html')


@chatbot_bp.route('/send', methods=['POST'])
def send_message():
    # CSRF skip for AJAX
    if 'user_id' not in session:
        return jsonify({'error': 'unauthorized'}), 401

    data = request.get_json(force=True, silent=True) or {}
    user_message = data.get('message', '').strip()
    history = data.get('history', [])

    if not user_message:
        return jsonify({'error': 'empty message'}), 400

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for h in history[-10:]:
        messages.append({"role": h['role'], "content": h['content']})
    messages.append({"role": "user", "content": user_message + "\n\n(Reply in English only. Do not use Bangla.)"})

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_predict": 512,
                }
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        assistant_reply = result['message']['content']
        return jsonify({'reply': assistant_reply})

    except requests.exceptions.ConnectionError:
        return jsonify({'error': 'Ollama is not running.'}), 503
    except requests.exceptions.Timeout:
        return jsonify({'error': 'Response timeout. Please try again.'}), 504
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@chatbot_bp.route('/status')
def status():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        models = [m['name'] for m in r.json().get('models', [])]
        return jsonify({'online': True, 'models': models})
    except:
        return jsonify({'online': False})
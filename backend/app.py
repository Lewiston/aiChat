from datetime import datetime
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from google import genai

from config import allowed_origins, database_url
from rate_limit import RateLimiter, too_many

load_dotenv()

MAX_MESSAGE_LENGTH = 2000
# Site-wide cap on chat messages a day, so many visitors together can't use up the Gemini quota.
CHAT_GLOBAL_PER_DAY = int(os.getenv("CHAT_GLOBAL_PER_DAY", "200"))
# gemini-2.5-flash is closed to new API keys; override with the GEMINI_MODEL env var if Google retires this one.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

app = Flask(__name__)
# Only the deployed frontend (and local dev) may call the API from a browser.
CORS(app, origins=allowed_origins())

app.config["SQLALCHEMY_DATABASE_URI"] = database_url("DATABASE_URL", "DB_URI")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
# Serverless databases close idle connections; check each one before use.
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}

db = SQLAlchemy(app)
limiter = RateLimiter(db)


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(12), nullable=False)
    message = db.Column(db.Text, nullable=False)
    createdAt = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def to_dict(self):
        return {"id": self.id, "sender": self.sender, "message": self.message, "createdAt": self.createdAt}


# Create the tables on start-up: on Vercel the `__main__` block below never runs.
with app.app_context():
    db.create_all()


def gemini_key():
    # GEMINI_API_KEY is the server-only name; VITE_API_KEY is the old one, kept for local .env files.
    return os.getenv("GEMINI_API_KEY") or os.getenv("VITE_API_KEY")


def client_response(user_message):
    """Ask Gemini for a reply. The key stays on the server, never in the browser."""
    try:
        client = genai.Client(api_key=gemini_key())
        response = client.models.generate_content(model=GEMINI_MODEL, contents=user_message)
        return response.text or "Sorry, I don't have an answer for that."
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return "Sorry, I'm having trouble responding right now."


# API to send a message: saves it, asks Gemini, saves and returns the reply
@app.route("/api/messages", methods=["POST"])
@limiter.limit_writes
def add_message():
    data = request.get_json(silent=True) or {}
    text = str(data.get("message", "")).strip()
    if not text:
        return jsonify({"error": "Type a message first."}), 400
    if len(text) > MAX_MESSAGE_LENGTH:
        return jsonify({"error": f"Messages can be at most {MAX_MESSAGE_LENGTH} characters."}), 400
    if not gemini_key():
        return jsonify({"error": "The bot isn't set up yet (no Gemini key on the server)."}), 503
    if limiter.hit("chat:global") > CHAT_GLOBAL_PER_DAY:
        return too_many("The bot is resting until tomorrow.")

    user_message = Message(sender="user", message=text)
    db.session.add(user_message)
    db.session.commit()

    bot_message = Message(sender="bot", message=client_response(text))
    db.session.add(bot_message)
    db.session.commit()
    return jsonify({"user": user_message.to_dict(), "bot": bot_message.to_dict()}), 201


# API to get all messages
@app.route("/api/messages", methods=["GET"])
def get_messages():
    all_messages = Message.query.order_by(Message.createdAt, Message.id).all()
    return jsonify([message.to_dict() for message in all_messages]), 200


# API to clear the chat
@app.route("/api/messages", methods=["DELETE"])
@limiter.limit_writes
def delete_message():
    db.session.query(Message).delete()
    db.session.commit()
    return jsonify({"message": "Messages deleted successfully"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port, host="0.0.0.0")


from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import sqlite3
import os
import uuid
from openai import OpenAI
from dotenv import load_dotenv
from database import create_database
load_dotenv()
create_database()


app = Flask(__name__)
CORS(app)


# IMAGE UPLOAD SETTINGS
UPLOAD_FOLDER = "uploads"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


# CHECK ALLOWED IMAGE FORMATS
def allowed_file(filename):
    return (
        "." in filename and
        filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# CONNECT TO DATABASE
def get_db_connection():
    conn = sqlite3.connect("findnest.db")
    conn.row_factory = sqlite3.Row
    return conn


# HOME ROUTE
@app.route("/")
def home():
    return "Welcome to FindNest Backend!"


# API 1: REPORT A LOST ITEM
@app.route("/api/lost-items", methods=["POST"])
def add_lost_item():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Invalid JSON data"}), 400

    item_name = data.get("item_name")

    if not item_name:
        return jsonify({"error": "Item name is required"}), 400

    category = data.get("category")
    location = data.get("location")
    description = data.get("description")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO lost_items
        (item_name, category, location, description)
        VALUES (?, ?, ?, ?)
    """, (item_name, category, location, description))

    conn.commit()
    item_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "message": "Lost item reported successfully!",
        "id": item_id
    }), 201


# API 2: REPORT A FOUND ITEM WITH IMAGE UPLOAD
@app.route("/api/found-items", methods=["POST"])
def add_found_item():

    # Read text details from either JSON or form data
    if request.is_json:
        data = request.get_json(silent=True) or {}
        image_file = None
    else:
        data = request.form
        image_file = request.files.get("itemPhoto")

    item_name = data.get("item_name")

    if not item_name:
        return jsonify({"error": "Item name is required"}), 400

    category = data.get("category")
    location = data.get("location")
    description = data.get("description")
    email = data.get("email")

    image_path = None

    # SAVE UPLOADED IMAGE
    if image_file and image_file.filename:

        if not allowed_file(image_file.filename):
            return jsonify({
                "error": "Invalid image format. Use PNG, JPG, JPEG, GIF or WEBP."
            }), 400

        original_filename = secure_filename(image_file.filename)

        extension = original_filename.rsplit(".", 1)[1].lower()
        unique_filename = str(uuid.uuid4()) + "." + extension

        image_file.save(
            os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)
        )

        image_path = unique_filename

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO found_items
        (item_name, category, location, description, email, image_path)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        item_name,
        category,
        location,
        description,
        email,
        image_path
    ))

    conn.commit()
    item_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "message": "Found item reported successfully!",
        "id": item_id,
        "image_path": image_path
    }), 201


# API 3: GET ALL LOST AND FOUND ITEMS
@app.route("/api/items", methods=["GET"])
def get_items():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM lost_items")
    lost_items = cursor.fetchall()

    cursor.execute("SELECT * FROM found_items")
    found_items = cursor.fetchall()

    conn.close()

    return jsonify({
        "lost_items": [dict(item) for item in lost_items],
        "found_items": [dict(item) for item in found_items]
    }), 200


# API 4: DISPLAY UPLOADED IMAGES
@app.route("/uploads/<filename>", methods=["GET"])
def get_uploaded_image(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )


# HANDLE FILES THAT EXCEED THE UPLOAD LIMIT
@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error": "Image is too large. Maximum size is 5 MB."
    }), 413
# API 5: AI CHATBOT
@app.route("/api/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Please enter a message."}), 400

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        return jsonify({
            "error": "AI chatbot is not configured yet. Please add an API key."
        }), 503

    try:
        client = OpenAI(api_key=api_key)

        response = client.responses.create(
            model="gpt-4.1-mini",
            instructions=(
                "You are FindNest's helpful lost-and-found assistant. "
                "Help users understand how to report lost and found items, "
                "search listings, and use FindNest. Be concise and friendly. "
                "Do not claim to have searched the database."
            ),
            input=user_message
        )

        return jsonify({"reply": response.output_text}), 200

    except Exception:
        return jsonify({
            "error": "The AI service is temporarily unavailable."
        }), 502


# RUN FLASK SERVER
if __name__ == "__main__":
    app.run(debug=False)


from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import uuid
import cloudinary
import cloudinary.uploader
from dotenv import load_dotenv
from database import create_database, get_db_connection

load_dotenv()

# CLOUDINARY CONFIGURATION
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True
)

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
        VALUES (%s, %s, %s, %s)
        RETURNING id
    """, (item_name, category, location, description))

    item_id = cursor.fetchone()["id"]

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({
        "message": "Lost item reported successfully!",
        "id": item_id
    }), 201


# API 2: REPORT A FOUND ITEM WITH CLOUDINARY IMAGE UPLOAD
@app.route("/api/found-items", methods=["POST"])
def add_found_item():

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

    if image_file and image_file.filename:

        if not allowed_file(image_file.filename):
            return jsonify({
                "error": "Invalid image format. Use PNG, JPG, JPEG, GIF or WEBP."
            }), 400

        try:
            upload_result = cloudinary.uploader.upload(
                image_file,
                folder="findnest",
                resource_type="image"
            )

            image_path = upload_result["secure_url"]

        except Exception:
            return jsonify({
                "error": "Image upload failed. Please try again."
            }), 502

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO found_items
        (item_name, category, location, description, email, image_path)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (
        item_name,
        category,
        location,
        description,
        email,
        image_path
    ))

    item_id = cursor.fetchone()["id"]

    conn.commit()
    cursor.close()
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

    cursor.execute("SELECT * FROM lost_items ORDER BY id")
    lost_items = cursor.fetchall()

    cursor.execute("SELECT * FROM found_items ORDER BY id")
    found_items = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify({
        "lost_items": [dict(item) for item in lost_items],
        "found_items": [dict(item) for item in found_items]
    }), 200


# API 4: DISPLAY OLD LOCALLY UPLOADED IMAGES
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


# API 5: FINDNEST RULE-BASED CHATBOT
@app.route("/api/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip().lower()

    if not user_message:
        return jsonify({"error": "Please enter a message."}), 400

    if any(word in user_message.split() for word in ["hello", "hi", "hey"]):
        reply = (
            "Hello! Welcome to FindNest. How can I help you today?"
        )

    elif "lost" in user_message:
        reply = (
            "If you have lost an item, open the Report Lost Item section "
            "and enter the item name, category, location and description. "
            "Your report will be added to FindNest."
        )

    elif "found" in user_message:
        reply = (
            "Found something? Open the Report Found Item section. "
            "Enter the item details, add a photo if available, and submit "
            "the form to help its owner find it."
        )

    elif any(word in user_message for word in [
        "search", "browse", "listing", "listings", "items"
    ]):
        reply = (
            "You can browse the Lost and Found listings on the FindNest "
            "home page. Check the item name, description and location "
            "to identify a possible match."
        )

    elif any(word in user_message for word in [
        "contact", "email", "owner"
    ]):
        reply = (
            "If a listing includes contact information, use it to get "
            "in touch with the person who reported the item. "
            "Please verify ownership before collecting an item."
        )

    elif any(word in user_message for word in [
        "how", "help", "use", "work"
    ]):
        reply = (
            "FindNest helps reunite people with lost belongings. "
            "You can report a lost item, report a found item with a photo, "
            "and browse existing listings."
        )

    elif any(word in user_message for word in [
        "thank", "thanks"
    ]):
        reply = (
            "You're welcome! I'm happy to help. "
            "Let me know if you need anything else."
        )

    else:
        reply = (
            "I'm the FindNest assistant! I can help with reporting lost "
            "items, reporting found items, browsing listings and contacting "
            "users. What would you like help with?"
        )

    return jsonify({"reply": reply}), 200


# RUN FLASK SERVER
if __name__ == "__main__":
    app.run(debug=False)

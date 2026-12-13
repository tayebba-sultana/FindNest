
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import re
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

# INITIALIZE DATABASE

create_database()

app = Flask(__name__)
CORS(app)

# IMAGE UPLOAD SETTINGS

UPLOAD_FOLDER = "uploads"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

VALID_STATUSES = {"Active", "Matched", "Returned"}


def allowed_file(filename):
    return (
        "." in filename and
        filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# AUTOMATIC MATCHING ALGORITHM

def calculate_match_score(lost_item, found_item):

    ignored_words = {
        "a", "an", "the", "and", "or", "with",
        "near", "found", "lost", "item", "my",
        "in", "at", "on", "of", "for",
        "blue", "black", "red", "green",
        "pink", "white", "yellow", "brown",
        "grey", "gray", "purple"
    }

    lost_name = (lost_item.get("item_name") or "").lower()
    found_name = (found_item.get("item_name") or "").lower()

    lost_words = set(re.findall(r"\w+", lost_name)) - ignored_words
    found_words = set(re.findall(r"\w+", found_name)) - ignored_words

    common_name_words = lost_words.intersection(found_words)

    if not common_name_words:
        return 0

    name_similarity = (
        len(common_name_words) /
        max(len(lost_words), len(found_words))
    )

    if name_similarity < 0.4:
        return 0

    score = int(name_similarity * 70)

    lost_category = (lost_item.get("category") or "").lower().strip()
    found_category = (found_item.get("category") or "").lower().strip()

    if lost_category and lost_category == found_category:
        score += 10

    lost_location = (lost_item.get("location") or "").lower().strip()
    found_location = (found_item.get("location") or "").lower().strip()

    if lost_location and found_location:

        if lost_location == found_location:
            score += 10

        elif (
            lost_location in found_location or
            found_location in lost_location
        ):
            score += 5

    lost_description = (
        lost_item.get("description") or ""
    ).lower()

    found_description = (
        found_item.get("description") or ""
    ).lower()

    lost_description_words = (
        set(re.findall(r"\w+", lost_description)) - ignored_words
    )

    found_description_words = (
        set(re.findall(r"\w+", found_description)) - ignored_words
    )

    common_description_words = (
        lost_description_words.intersection(found_description_words)
    )

    score += min(10, len(common_description_words) * 2)

    return min(score, 100)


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

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO lost_items
        (item_name, category, location, description, status)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """, (
        item_name,
        data.get("category"),
        data.get("location"),
        data.get("description"),
        "Active"
    ))

    item_id = cursor.fetchone()["id"]

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({
        "message": "Lost item reported successfully!",
        "id": item_id,
        "status": "Active"
    }), 201


# API 2: REPORT A FOUND ITEM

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
        (item_name, category, location, description, email, image_path, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (
        item_name,
        category,
        location,
        description,
        email,
        image_path,
        "Active"
    ))

    item_id = cursor.fetchone()["id"]

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({
        "message": "Found item reported successfully!",
        "id": item_id,
        "image_path": image_path,
        "status": "Active"
    }), 201


# API 3: GET ALL ITEMS

@app.route("/api/items", methods=["GET"])
def get_items():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM lost_items ORDER BY id DESC")
    lost_items = cursor.fetchall()

    cursor.execute("SELECT * FROM found_items ORDER BY id DESC")
    found_items = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify({
        "lost_items": [dict(item) for item in lost_items],
        "found_items": [dict(item) for item in found_items]
    }), 200


# API 4: UPDATE ITEM STATUS

@app.route("/api/items/<item_type>/<int:item_id>/status", methods=["PATCH"])
def update_item_status(item_type, item_id):

    tables = {
        "lost": "lost_items",
        "found": "found_items"
    }

    if item_type not in tables:
        return jsonify({"error": "Invalid item type."}), 400

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    if new_status not in VALID_STATUSES:
        return jsonify({
            "error": "Status must be Active, Matched or Returned."
        }), 400

    table = tables[item_type]

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        f"""
        UPDATE {table}
        SET status = %s
        WHERE id = %s
        RETURNING id, status
        """,
        (new_status, item_id)
    )

    updated_item = cursor.fetchone()

    conn.commit()
    cursor.close()
    conn.close()

    if not updated_item:
        return jsonify({"error": "Item not found."}), 404

    return jsonify({
        "message": "Item status updated successfully!",
        "id": updated_item["id"],
        "status": updated_item["status"]
    }), 200


# API 5: AUTOMATIC MATCHING

@app.route("/api/matches/<int:lost_item_id>", methods=["GET"])
def find_matches(lost_item_id):

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM lost_items WHERE id = %s",
        (lost_item_id,)
    )

    lost_item = cursor.fetchone()

    if not lost_item:
        cursor.close()
        conn.close()

        return jsonify({"error": "Lost item not found."}), 404

    if lost_item["status"] != "Active":
        cursor.close()
        conn.close()

        return jsonify({
            "lost_item": dict(lost_item),
            "matches": []
        }), 200

    cursor.execute("""
        SELECT * FROM found_items
        WHERE status = 'Active'
    """)

    found_items = cursor.fetchall()

    cursor.close()
    conn.close()

    matches = []

    for found_item in found_items:

        score = calculate_match_score(lost_item, found_item)

        if score >= 40:
            match = dict(found_item)
            match["match_score"] = score
            matches.append(match)

    matches.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    return jsonify({
        "lost_item": dict(lost_item),
        "matches": matches
    }), 200


# API 6: OLD LOCAL IMAGES

@app.route("/uploads/<filename>", methods=["GET"])
def get_uploaded_image(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )


# FILE SIZE ERROR

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error": "Image is too large. Maximum size is 5 MB."
    }), 413


# API 7: RULE-BASED CHATBOT

@app.route("/api/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip().lower()

    if not user_message:
        return jsonify({
            "error": "Please enter a message."
        }), 400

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
        "status", "returned", "matched"
    ]):

        reply = (
            "Each listing displays its current status. "
            "Active means it is still open, Matched means a possible "
            "match has been confirmed, and Returned means the item "
            "has been reunited with its owner."
        )

    elif any(word in user_message for word in [
        "how", "help", "use", "work"
    ]):

        reply = (
            "FindNest helps reunite people with lost belongings. "
            "You can report a lost item, report a found item with a photo, "
            "browse listings and track item statuses."
        )

    elif any(word in user_message for word in ["thank", "thanks"]):

        reply = (
            "You're welcome! I'm happy to help. "
            "Let me know if you need anything else."
        )

    else:

        reply = (
            "I'm the FindNest assistant! I can help with reporting lost "
            "items, reporting found items, browsing listings, tracking "
            "statuses and contacting users."
        )

    return jsonify({"reply": reply}), 200


# RUN FLASK SERVER

if __name__ == "__main__":
    app.run(debug=False)

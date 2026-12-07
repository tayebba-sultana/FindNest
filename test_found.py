import urllib.request
import json

url = "http://127.0.0.1:5000/api/found-items"

data = {
    "item_name": "Black Wallet",
    "category": "Personal Items",
    "location": "College Canteen",
    "description": "Black wallet found near the canteen.",
    "email": "test@example.com",
    "image_path": "wallet.jpg"
}

json_data = json.dumps(data).encode("utf-8")

req = urllib.request.Request(
    url,
    data=json_data,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    response = urllib.request.urlopen(req)
    print("Status Code:", response.status)
    print("Response:", response.read().decode("utf-8"))

except Exception as e:
    print("Error:", e)

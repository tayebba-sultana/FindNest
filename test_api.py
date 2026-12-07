
import urllib.request
import json

url = "http://127.0.0.1:5000/api/lost-items"

data = {
    "item_name": "Blue Water Bottle",
    "category": "Personal Items",
    "location": "College Library",
    "description": "A blue water bottle lost near the library."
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

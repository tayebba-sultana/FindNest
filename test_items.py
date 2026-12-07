import urllib.request

url = "http://127.0.0.1:5000/api/items"

try:
    response = urllib.request.urlopen(url)

    print("Status Code:", response.status)
    print("Response:", response.read().decode("utf-8"))

except Exception as e:
    print("Error:", e)

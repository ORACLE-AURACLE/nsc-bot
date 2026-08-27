import os
import urllib.request
import json

from dotenv import load_dotenv

load_dotenv()

token = os.getenv("BOT_TOKEN")

url = f"https://api.telegram.org/bot{token}/getUpdates"

with urllib.request.urlopen(url) as response:
    data = json.loads(response.read().decode())

print(json.dumps(data, indent=2))
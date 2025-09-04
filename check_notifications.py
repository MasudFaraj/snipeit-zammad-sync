import requests
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), 'integration.env'))

# Zammad-API-Zugang
ZAMMAD_URL = os.getenv("ZAMMAD_URL")
API_TOKEN = os.getenv('ZAMMAD_API_TOKEN')

headers = {
    "Authorization": f"Token token={API_TOKEN}",
    "Content-Type": "application/json"
}

# Ungelesene Benachrichtigungen abrufen
url = f"{ZAMMAD_URL}/api/v1/notifications"
response = requests.get(url, headers=headers)

if response.status_code != 200:
    print(f"Fehler beim Abrufen der Notifications: {response.status_code}")
else:
    data = response.json()
    unread = [n for n in data if not n.get("seen")]
    print(f"Ungelesene Benachrichtigungen: {len(unread)}")
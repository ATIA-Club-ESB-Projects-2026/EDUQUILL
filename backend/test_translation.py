"""
Test script pour l'endpoint de traduction.
"""
import requests
import json
import os

url = "http://localhost:8000/api/v1/translation/chat"

payload = {
    "query": "C'est quoi l'écoute active ?",
    "session_id": "test-session",
    "user_lang": "en",
    "k": 3,
    "model": "llama-3.1-8b-instant",
    "provider_type": "groq",
    "api_key": os.environ.get("GROQ_API_KEY", "")
}

print("📤 Envoi de la requête...")
print(f"Payload: {json.dumps(payload, indent=2)}")

response = requests.post(url, json=payload)

print(f"\n📥 Réponse HTTP: {response.status_code}")
print(f"Headers: {dict(response.headers)}")

try:
    print(f"\n📄 Body (JSON):")
    print(json.dumps(response.json(), indent=2))
except:
    print(f"\n📄 Body (raw):")
    print(response.text)
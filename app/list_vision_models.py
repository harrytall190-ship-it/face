import os
import groq
from dotenv import load_dotenv

load_dotenv()
client = groq.Client(api_key=os.getenv("GROQ_API_KEY"))

try:
    models = client.models.list()
    for model in models.data:
        if "vision" in model.id.lower() or "llava" in model.id.lower() or "scout" in model.id.lower():
            print(f"ID: {model.id}")
except Exception as e:
    print(f"Error: {e}")

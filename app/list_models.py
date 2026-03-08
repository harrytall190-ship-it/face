import os
import groq
from dotenv import load_dotenv

load_dotenv()
client = groq.Client(api_key=os.getenv("GROQ_API_KEY"))

try:
    models = client.models.list()
    for model in models.data:
        print(f"ID: {model.id}")
except Exception as e:
    print(f"Error: {e}")

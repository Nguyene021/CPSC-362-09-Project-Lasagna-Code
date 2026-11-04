
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# Load the API key from your .env file
load_dotenv(Path(__file__).parent / ".env")

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

# Connect to Gemini
client = genai.Client(api_key=api_key)

# Send a simple test request
response = client.models.generate_content(
    model=model,
    contents="Say hello to Pawgress in one sentence."
)

# Print Gemini's response
print(response.text)

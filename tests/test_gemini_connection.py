
import os
import logging

from dotenv import load_dotenv
from google import genai
from google.genai.errors import ServerError

# Load the configured API key and model name.
load_dotenv()

logging.basicConfig(level=logging.INFO)

def main():
    # Read the model configuration from the environment.
    model = os.getenv("GEMINI_MODEL")
    api_key = os.getenv("GEMINI_API_KEY")

    if not model or not api_key:
        raise ValueError("Gemini model or API key is missing.")

    # Initialize the Gemini client.
    client = genai.Client(api_key=api_key)

    try:
        # Send a minimal request to verify model availability.
        response = client.models.generate_content(
            model=model,
            contents="Reply with exactly: Gemini connection successful."
        )

        print("Model:", model)
        print("Response:", response.text)

    except ServerError:
        # Report server-side failures separately from application errors.
        logging.exception("Gemini server is currently unavailable.")

if __name__ == "__main__":
    main()

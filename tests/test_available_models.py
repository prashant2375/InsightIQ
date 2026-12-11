
import os

from dotenv import load_dotenv
from google import genai

# Load the Gemini API key from the project environment.
load_dotenv()

# Initialize the Gemini client using the configured API key.
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def main():
    try:
        # Retrieve models visible to the configured API key.
        models = client.models.list()

        print("\nAvailable Gemini models:\n")

        for model in models:
            # Show only models supporting text generation.
            actions = model.supported_actions or []

            if "generateContent" in actions:
                print("Model:", model.name)
                print("Supported actions:", actions)
                print("-" * 50)

    except (ValueError, TypeError):
        # Report configuration or response-handling problems.
        print("Invalid configuration or model metadata.")

    except Exception:
        # Log unexpected SDK errors during model discovery.
        import logging
        logging.exception("Failed to retrieve available models.")


if __name__ == "__main__":
    main()

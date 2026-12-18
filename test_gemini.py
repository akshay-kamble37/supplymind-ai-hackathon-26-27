
import os
from google import genai

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is not configured.")

if not model:
    raise RuntimeError("GEMINI_MODEL is not configured.")

client = genai.Client(api_key=api_key)

response = client.models.generate_content(
    model=model,
    contents=(
        "You are testing the SupplyMind AI project. "
        "Explain in three short points how AI agents can help "
        "with inventory, procurement, and logistics."
    ),
)

print("\n--- GEMINI RESPONSE ---\n")
print(response.text)

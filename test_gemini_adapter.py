
from app.local_model import (
    hosted_enabled,
    ai_provider,
    chat_model,
    request,
    choose_tools,
)

print("Hosted enabled:", hosted_enabled())
print("Provider:", ai_provider())
print("Model:", chat_model())

# Test 1: Basic model request through our adapter.
response = request(
    "/v1/chat/completions",
    {
        "model": chat_model(),
        "messages": [
            {
                "role": "system",
                "content": "You are a supply chain AI assistant."
            },
            {
                "role": "user",
                "content": "Explain inventory management in two points."
            }
        ],
        "temperature": 0.2,
        "max_tokens": 200
    },
    timeout=30
)

print("\n--- GEMINI ADAPTER RESPONSE ---")
print(response["choices"][0]["message"]["content"])

# Test 2: Verify restricted tool selection.
allowed_tools = [
    {
        "name": "get_inventory",
        "description": "Read current inventory"
    },
    {
        "name": "search_suppliers",
        "description": "Search available suppliers"
    },
    {
        "name": "validate_budget",
        "description": "Check budget constraints"
    }
]

selected = choose_tools(
    "Check inventory and identify possible suppliers.",
    allowed_tools
)

print("\n--- SELECTED TOOLS ---")
print(selected)

assert isinstance(selected, list)
assert len(selected) > 0
assert set(selected).issubset(
    {tool["name"] for tool in allowed_tools}
)

print("\nGemini adapter tests passed!")

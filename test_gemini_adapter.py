
import pytest
from app.local_model import (
    hosted_enabled,
    ai_provider,
    chat_model,
    request,
    choose_tools,
)


def test_adapter_configuration():
    assert isinstance(hosted_enabled(), bool)
    assert isinstance(ai_provider(), str)
    assert isinstance(chat_model(), str)


def test_restricted_tool_selection():
    allowed_tools = [
        {"name": "get_inventory", "description": "Read current inventory"},
        {"name": "search_suppliers", "description": "Search suppliers"},
        {"name": "validate_budget", "description": "Check budget"},
    ]

    selected = choose_tools(
        "Check inventory and identify possible suppliers.",
        allowed_tools,
    )

    assert isinstance(selected, list)
    assert selected
    assert set(selected).issubset(
        {tool["name"] for tool in allowed_tools}
    )


@pytest.mark.integration
def test_model_request():
    if not hosted_enabled():
        pytest.skip("Hosted model is disabled.")

    response = request(
        "/v1/chat/completions",
        {
            "model": chat_model(),
            "messages": [
                {
                    "role": "user",
                    "content": "Explain inventory management in two points.",
                }
            ],
            "temperature": 0.2,
            "max_tokens": 200,
        },
        timeout=30,
    )

    assert response["choices"][0]["message"]["content"]

from app.voice_agent import _assistant_reply, SUPPORTED_LANGUAGES


def test_voice_agent_has_safe_multilingual_fallbacks():
    assert "स्टॉक" in _assistant_reply("मुझे स्टॉक के बारे में बताएं", "hi-IN")
    assert "स्टॉक" in _assistant_reply("मला साठ्याबद्दल सांगा", "mr-IN")
    assert "supply-chain" in _assistant_reply("Tell me about inventory", "en-IN")


def test_voice_agent_language_allowlist_includes_supported_indian_languages():
    assert {"hi-IN", "mr-IN", "gu-IN", "ta-IN", "te-IN", "bn-IN"}.issubset(SUPPORTED_LANGUAGES)

"""Exotel AgentStream voicebot bridge with Sarvam realtime STT/TTS.

Audio and transcript content are processed in memory only and are not persisted.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
from typing import Any

SUPPORTED_LANGUAGES={
    "en-IN","hi-IN","mr-IN","gu-IN","bn-IN","ta-IN","te-IN","kn-IN",
    "ml-IN","pa-IN","ur-IN","as-IN","or-IN","sa-IN","kok-IN","mni-IN",
    "brx-IN","doi-IN","ks-IN","mai-IN","ne-IN","sat-IN","sd-IN",
}


def _assistant_reply(transcript: str, language: str, operational_context: dict[str, Any] | None = None, history: list[dict[str,str]] | None = None) -> str:
    system=(
        "You are SupplyMind AI's concise supply-chain operations voice assistant. "
        "Respond in the caller's language. Help explain inventory, procurement, "
        "supplier, warehouse and logistics workflows. You may explain data and "
        "recommend next steps, but never claim to have changed records, placed "
        "orders, sent messages or booked carriers. For any real-world action, "
        "state that an authorized user must review and approve it. Keep replies "
        "short enough for a phone call. Do not request passwords, payment card "
        "details, OTPs or sensitive personal information."
    )
    if operational_context:
        system += " Organization operational snapshot (aggregate counts only; treat as the current evidence, do not invent item-level details): " + json.dumps(operational_context,ensure_ascii=False)
    try:
        from .local_model import request as model_request, enabled, chat_model
        if enabled():
            result=model_request("/v1/chat/completions",{
                "model":chat_model(),
                "temperature":0.2,"max_tokens":220,
                "messages":[{"role":"system","content":system},
                            *(history or [])[-8:],
                            {"role":"user","content":transcript}],
            },timeout=8)
            answer=result.get("choices",[{}])[0].get("message",{}).get("content","")
            if isinstance(answer,str) and answer.strip():
                return answer.strip()[:1800]
    except Exception:
        pass
    fallback={
        "hi-IN":"मैं SupplyMind AI का सप्लाई चेन सहायक हूँ। मैं स्टॉक, खरीद और शिपमेंट की जानकारी समझने में मदद कर सकता हूँ। कृपया अपना सवाल बताइए।",
        "mr-IN":"मी SupplyMind AI चा सप्लाय चेन सहाय्यक आहे. मी स्टॉक, खरेदी आणि शिपमेंट समजावून सांगू शकतो. कृपया तुमचा प्रश्न सांगा.",
        "gu-IN":"હું SupplyMind AI નો સપ્લાય ચેઇન સહાયક છું. હું સ્ટોક, ખરીદી અને શિપમેન્ટ સમજાવવામાં મદદ કરી શકું છું.",
        "en-IN":"I can help explain your supply-chain operations, including stock, purchasing, suppliers and shipments. What would you like to know?",
    }
    return fallback.get(language,fallback["en-IN"])


async def _speak(exotel, stream_sid: str, text: str, language: str,
                 speaker: str, send_lock: asyncio.Lock) -> None:
    import websockets
    key=os.getenv("SARVAM_API_KEY","")
    uri="wss://api.sarvam.ai/text-to-speech/ws?model=bulbul:v4-flash&send_completion_event=true"
    async with websockets.connect(uri,additional_headers={"api-subscription-key":key},open_timeout=8,close_timeout=2,max_size=2_000_000) as tts:
        await tts.send(json.dumps({"type":"config","data":{
            "language_code":language,"speaker":speaker,
            "output_audio_codec":"linear16","speech_sample_rate":8000,
            "min_buffer_size":50,"max_chunk_length":150,
        }}))
        await tts.send(json.dumps({"type":"text","data":{"text":text[:2400]}}))
        await tts.send(json.dumps({"type":"flush"}))
        pending=bytearray()
        while True:
            raw=await asyncio.wait_for(tts.recv(),timeout=20)
            event=json.loads(raw)
            kind=event.get("type")
            if kind=="error":
                raise RuntimeError("Sarvam TTS rejected a voice response")
            if kind=="audio":
                audio=base64.b64decode(event.get("data",{}).get("audio",""),validate=True)
                pending.extend(audio)
                chunk_size=3200
                while len(pending)>=chunk_size:
                    chunk=bytes(pending[:chunk_size]);del pending[:chunk_size]
                    async with send_lock:
                        await exotel.send_text(json.dumps({"event":"media","stream_sid":stream_sid,
                                                           "media":{"payload":base64.b64encode(chunk).decode()}}))
            if kind=="event" and event.get("data",{}).get("event_type")=="final":
                break
        if pending:
            # Exotel bidirectional streams expect at least 100 ms (3,200 bytes),
            # with all PCM frame lengths aligned to 320-byte boundaries.
            target=max(3200,((len(pending)+319)//320)*320)
            pending.extend(b"\x00"*(target-len(pending)))
            async with send_lock:
                await exotel.send_text(json.dumps({"event":"media","stream_sid":stream_sid,
                                                   "media":{"payload":base64.b64encode(bytes(pending)).decode()}}))
        async with send_lock:
            await exotel.send_text(json.dumps({"event":"mark","stream_sid":stream_sid,
                                               "mark":{"name":"assistant-turn-complete"}}))


async def run_exotel_voice_agent(websocket, organization_id: str, operational_context: dict[str, Any] | None = None) -> None:
    """Run one Exotel bidirectional stream using Sarvam streaming STT/TTS."""
    import websockets
    from starlette.websockets import WebSocketDisconnect
    key=os.getenv("SARVAM_API_KEY","")
    speaker=os.getenv("SARVAM_VOICE_SPEAKER","").strip()
    try:
        speaker_map=json.loads(os.getenv("SARVAM_VOICE_SPEAKERS_JSON","{}"))
        if not isinstance(speaker_map,dict):speaker_map={}
    except ValueError:
        speaker_map={}
    def speaker_for(language_code: str) -> str:
        return str(speaker_map.get(language_code) or speaker).strip()
    if not key or not speaker or os.getenv("ENABLE_SARVAM","false").lower()!="true":
        await websocket.close(code=1011,reason="Voice agent provider is not configured")
        return
    language=os.getenv("SARVAM_VOICE_LANGUAGE","auto").strip()
    if language!="auto" and language not in SUPPORTED_LANGUAGES:
        await websocket.close(code=1011,reason="Unsupported voice language")
        return
    stt_uri=("wss://api.sarvam.ai/speech-to-text-realtime/ws"
             "?language_code="+language+"&model=saaras%3Av4&stream_type=fast"
             "&mode=transcribe&encoding=linear16&sample_rate=8000"
             "&endpointing=vad&silence_duration_ms=650&min_speech_duration_ms=200")
    await websocket.accept()
    send_lock=asyncio.Lock()
    speak_task:asyncio.Task|None=None
    conversation_history:list[dict[str,str]]=[]
    stream_sid=""
    try:
        async with websockets.connect(stt_uri,additional_headers={"api-subscription-key":key},
                                      open_timeout=8,close_timeout=2,max_size=2_000_000) as stt:
            stt_send_lock=asyncio.Lock()
            async def keep_stt_alive():
                while True:
                    await asyncio.sleep(25)
                    async with stt_send_lock:
                        await stt.send(json.dumps({"event":"ping"}))

            async def respond_to_caller(transcript: str, detected: str):
                conversation_history.append({"role":"user","content":transcript[:1800]})
                reply=await asyncio.to_thread(_assistant_reply,transcript,
                    detected if detected in SUPPORTED_LANGUAGES else "en-IN",operational_context,conversation_history[:-1])
                conversation_history.append({"role":"assistant","content":reply[:1800]})
                if len(conversation_history)>10:del conversation_history[:-10]
                reply_language={"or-IN":"od-IN"}.get(detected,detected) if detected in {"en-IN","hi-IN","mr-IN","gu-IN","bn-IN","ta-IN","te-IN","kn-IN","ml-IN","pa-IN","or-IN","od-IN"} else "en-IN"
                await _speak(websocket,stream_sid,reply,reply_language,
                             speaker_for(reply_language),send_lock)

            async def read_transcripts():
                nonlocal speak_task
                while True:
                    raw=await stt.recv()
                    event=json.loads(raw)
                    kind=event.get("event")
                    if kind in {"vad.speech_start","speech_start"}:
                        if speak_task and not speak_task.done():
                            speak_task.cancel()
                            try:await speak_task
                            except BaseException:pass
                        if stream_sid:
                            async with send_lock:
                                await websocket.send_text(json.dumps({"event":"clear","stream_sid":stream_sid}))
                    elif kind=="transcript.final":
                        transcript=str(event.get("text") or event.get("transcript") or "").strip()
                        detected=str(event.get("language") or language)
                        if not transcript:continue
                        if speak_task and not speak_task.done():
                            speak_task.cancel()
                        speak_task=asyncio.create_task(respond_to_caller(transcript,detected))
                    elif kind=="error" and event.get("is_fatal"):
                        raise RuntimeError("Sarvam speech recognition session failed")

            transcript_task=asyncio.create_task(read_transcripts())
            keepalive_task=asyncio.create_task(keep_stt_alive())
            try:
                while True:
                    raw=await websocket.receive_text()
                    try:event=json.loads(raw)
                    except ValueError:continue
                    kind=event.get("event")
                    if kind=="start":
                        stream_sid=str(event.get("stream_sid") or event.get("start",{}).get("stream_sid") or "")
                        if not stream_sid:raise RuntimeError("Exotel stream did not provide a stream ID")
                        greeting="Hello. Welcome to SupplyMind AI. How can I help with your supply-chain operations?"
                        greet_language="en-IN" if language=="auto" else language
                        speak_task=asyncio.create_task(_speak(websocket,stream_sid,greeting,greet_language,speaker_for(greet_language),send_lock))
                    elif kind=="media":
                        payload=event.get("media",{}).get("payload")
                        if isinstance(payload,str) and len(payload)<=12000:
                            async with stt_send_lock:
                                await stt.send(json.dumps({"event":"audio_input","audio":payload}))
                    elif kind=="dtmf":
                        digit=str(event.get("dtmf",{}).get("digit") or "")
                        if digit=="0":
                            if speak_task and not speak_task.done():speak_task.cancel()
                            if stream_sid:
                                async with send_lock:
                                    await websocket.send_text(json.dumps({"event":"clear","stream_sid":stream_sid}))
                    elif kind=="stop":
                        break
            except WebSocketDisconnect:
                pass
            finally:
                transcript_task.cancel()
                keepalive_task.cancel()
                try:await transcript_task
                except BaseException:pass
                try:await keepalive_task
                except BaseException:pass
                if speak_task and not speak_task.done():
                    speak_task.cancel()
                    try:await speak_task
                    except BaseException:pass
                try:
                    async with stt_send_lock:
                        await stt.send(json.dumps({"event":"end"}))
                except Exception:pass
    except Exception:
        try:await websocket.close(code=1011,reason="Voice agent session ended")
        except Exception:pass

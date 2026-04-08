"""
Google Cloud Text-to-Speech helper for Pomodoro announcements.
"""

import base64

from app.config import get_settings
from app.utils.logger import get_logger

try:
    from google.cloud import texttospeech
except ImportError:
    texttospeech = None

settings = get_settings()
log = get_logger(__name__)


def synthesize_speech_mp3_base64(text: str) -> str | None:
    """Return base64-encoded MP3 bytes for the provided announcement."""
    if not texttospeech:
        log.warning("google-cloud-texttospeech is not installed. Skipping TTS synthesis.")
        return None

    try:
        client = texttospeech.TextToSpeechClient()
        synthesis_input = texttospeech.SynthesisInput(text=text)
        voice = texttospeech.VoiceSelectionParams(
            language_code=settings.TTS_LANGUAGE_CODE,
            name=settings.TTS_VOICE_NAME,
        )
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=settings.TTS_SPEAKING_RATE,
        )

        response = client.synthesize_speech(
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config,
        )
        return base64.b64encode(response.audio_content).decode("utf-8")
    except Exception as exc:
        log.error(f"Pomodoro TTS synthesis failed: {exc}")
        return None

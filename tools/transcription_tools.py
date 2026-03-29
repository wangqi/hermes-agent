#!/usr/bin/env python3
"""
Transcription Tools Module

Provides speech-to-text transcription using multiple providers:
- Groq (free, fast) - whisper-large-v3-turbo
- OpenAI - whisper-1, gpt-4o-mini-transcribe, gpt-4o-transcribe
- speaches (local) - Systran/faster-whisper-large-v3
  Runs a local OpenAI-compatible server: https://github.com/speaches-ai/speaches
  Default endpoint: http://localhost:8000/v1
  Override with stt.base_url in ~/.hermes/config.yaml

Used by the messaging gateway to automatically transcribe voice messages
sent by users on Telegram, Discord, WhatsApp, and Slack.

Supported input formats: mp3, mp4, mpeg, mpga, m4a, wav, webm, ogg

Usage:
    from tools.transcription_tools import transcribe_audio

    result = transcribe_audio("/path/to/audio.ogg")
    if result["success"]:
        print(result["transcript"])
"""

import logging
import os
import yaml
from pathlib import Path
from typing import Optional, Dict, Any

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

# Default STT models per provider
DEFAULT_MODELS = {
    "groq": "whisper-large-v3-turbo",
    "openai": "whisper-1",
    "speaches": "Systran/faster-whisper-large-v3",
}

# API base URLs per provider
API_BASE_URLS = {
    "groq": "https://api.groq.com/openai/v1",
    "openai": "https://api.openai.com/v1",
    "speaches": "http://localhost:8000/v1",
}

# Supported audio formats
SUPPORTED_FORMATS = {".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".wav", ".webm", ".ogg"}
LOCAL_NATIVE_AUDIO_FORMATS = {".wav", ".aiff", ".aif"}
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB

# Known model sets for auto-correction
OPENAI_MODELS = {"whisper-1", "gpt-4o-mini-transcribe", "gpt-4o-transcribe"}
GROQ_MODELS = {"whisper-large-v3", "whisper-large-v3-turbo", "distil-whisper-large-v3-en"}

# Singleton for the local model — loaded once, reused across calls
_local_model: Optional[object] = None
_local_model_name: Optional[str] = None

# ---------------------------------------------------------------------------
# Config helpers
# ---------------------------------------------------------------------------


def get_stt_model_from_config() -> Optional[str]:
    """Read the STT model name from ~/.hermes/config.yaml.

    Returns the value of ``stt.model`` if present, otherwise ``None``.
    Silently returns ``None`` on any error (missing file, bad YAML, etc.).
    """
    try:
        import yaml
        cfg_path = get_hermes_home() / "config.yaml"
        if cfg_path.exists():
            with open(cfg_path) as f:
                data = yaml.safe_load(f) or {}
            return data.get("stt", {}).get("model")
    except Exception:
        pass
    return None



def _load_stt_config() -> dict:
    """Load STT configuration from config.yaml"""
    config_path = Path.home() / ".hermes" / "config.yaml"
    default_config = {
        "enabled": True,
        "provider": "groq",
        "model": None,
    }

    if not config_path.exists():
        return default_config

    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)

        stt_config = config.get("stt", {})
        return {**default_config, **stt_config}
    except Exception as e:
        logger.warning(f"Failed to load STT config: {e}")
        return default_config


def _get_api_key(provider: str) -> Optional[str]:
    """Get API key for the specified provider"""
    if provider == "groq":
        # Try GROQ_API_KEY first, then .env file
        key = os.getenv("GROQ_API_KEY")
        if not key:
            env_path = Path.home() / ".hermes" / ".env"
            if env_path.exists():
                with open(env_path) as f:
                    for line in f:
                        if line.startswith("GROQ_API_KEY="):
                            key = line.strip().split("=", 1)[1]
                            break
        return key
    elif provider == "openai":
        return os.getenv("VOICE_TOOLS_OPENAI_KEY") or os.getenv("OPENAI_API_KEY")
    elif provider == "speaches":
        # speaches doesn't require an API key, but the OpenAI SDK requires a non-empty value
        return "local"
    return None


def transcribe_audio(file_path: str, model: Optional[str] = None, provider: Optional[str] = None) -> dict:
    """
    Transcribe an audio file using the configured STT provider.

    Args:
        file_path: Absolute path to the audio file to transcribe.
        model:     STT model to use. Defaults to config or provider default.
        provider:  STT provider ("groq" or "openai"). Defaults to config.

    Returns:
        dict with keys:
          - "success" (bool): Whether transcription succeeded
          - "transcript" (str): The transcribed text (empty on failure)
          - "error" (str, optional): Error message if success is False
    """
    # Load config
    stt_config = _load_stt_config()

    # Determine provider (config > parameter > default)
    if provider is None:
        provider = stt_config.get("provider", "groq")

    # Get API key
    api_key = _get_api_key(provider)
    if not api_key:
        return {
            "success": False,
            "transcript": "",
            "error": f"{provider.upper()}_API_KEY not set",
        }

    audio_path = Path(file_path)
    
    # Validate file exists
    if not audio_path.exists():
        return {
            "success": False,
            "transcript": "",
            "error": f"Audio file not found: {file_path}",
        }
    
    if not audio_path.is_file():
        return {
            "success": False,
            "transcript": "",
            "error": f"Path is not a file: {file_path}",
        }
    
    # Validate file extension
    if audio_path.suffix.lower() not in SUPPORTED_FORMATS:
        return {
            "success": False,
            "transcript": "",
            "error": f"Unsupported file format: {audio_path.suffix}. Supported formats: {', '.join(sorted(SUPPORTED_FORMATS))}",
        }
    
    # Validate file size
    try:
        file_size = audio_path.stat().st_size
        if file_size > MAX_FILE_SIZE:
            return {
                "success": False,
                "transcript": "",
                "error": f"File too large: {file_size / (1024*1024):.1f}MB (max {MAX_FILE_SIZE / (1024*1024)}MB)",
            }
    except OSError as e:
        logger.error("Failed to get file size for %s: %s", file_path, e, exc_info=True)
        return {
            "success": False,
            "transcript": "",
            "error": f"Failed to access file: {e}",
        }

    # Determine model (parameter > config > provider default)
    if model is None:
        model = stt_config.get("model") or DEFAULT_MODELS.get(provider, "whisper-1")

    base_url = stt_config.get("base_url") or API_BASE_URLS.get(provider, "https://api.openai.com/v1")

    try:
        from openai import OpenAI, APIError, APIConnectionError, APITimeoutError

        client = OpenAI(api_key=api_key, base_url=base_url)

        with open(file_path, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                response_format="text",
            )

        # The response is a plain string when response_format="text"
        transcript_text = str(transcription).strip()

        logger.info(f"Transcribed {audio_path.name} ({len(transcript_text)} chars) via {provider}")

        return {
            "success": True,
            "transcript": transcript_text,
        }

    except Exception as e:
        logger.error(f"Transcription error ({provider}): {e}")
        return {
            "success": False,
            "transcript": "",
            "error": f"Permission denied: {file_path}",
        }
    except APIConnectionError as e:
        logger.error("API connection error during transcription: %s", e, exc_info=True)
        return {
            "success": False,
            "transcript": "",
            "error": f"Connection error: {e}",
        }
    except APITimeoutError as e:
        logger.error("API timeout during transcription: %s", e, exc_info=True)
        return {
            "success": False,
            "transcript": "",
            "error": f"Request timeout: {e}",
        }
    except APIError as e:
        logger.error("OpenAI API error during transcription: %s", e, exc_info=True)
        return {
            "success": False,
            "transcript": "",
            "error": f"API error: {e}",
        }
    except Exception as e:
        logger.error("Unexpected error during transcription: %s", e, exc_info=True)
        return {
            "success": False,
            "transcript": "",
            "error": f"Transcription failed: {e}",
        }

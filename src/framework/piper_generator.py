"""
Piper TTS Generator
====================
Subprocess-based wrapper for the Piper text-to-speech engine.
Piper runs entirely on CPU and produces high-quality .wav files locally.

Usage:
    from framework.piper_generator import PiperGenerator

    gen = PiperGenerator(models_dir="C:/Projects/Small Models/Piper")
    path = gen.generate("Beware the hollow ones.", speaker="game_master")
    # Returns: absolute path to .wav file, or None if Piper unavailable

Model files (.onnx + .onnx.json) should live under PIPER_MODELS_DIR.
See: https://github.com/rhasspy/piper/releases
"""

import os
import sys
import uuid
import logging
import subprocess
import shutil
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


# Default speaker → model file mapping
# Users can add models from https://huggingface.co/rhasspy/piper-voices
VOICE_MODEL_MAP = {
    "director":    "en_US-amy-medium.onnx",
    "merchant":    "en_US-ryan-high.onnx",
    "game_master": "en_US-kristin-medium.onnx",
    "default":     "en_US-lessac-medium.onnx",
}


class PiperGenerator:
    """
    Wraps the Piper TTS binary for local, offline voice synthesis.

    Graceful degradation:
        - If the piper binary is not found, all calls return None.
        - If a specific model is missing, falls back to 'default' model.
        - If the default model is also missing, returns None.
    """

    def __init__(
        self,
        models_dir: str = "C:/Projects/Small Models/Piper",
        output_dir: Optional[str] = None,
        binary: Optional[str] = None,
    ):
        self.models_dir = Path(models_dir)
        self.output_dir = Path(output_dir) if output_dir else Path("data/voice")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Locate piper binary: explicit arg > env var > PATH search > common install locations
        self.binary = self._resolve_binary(binary)

        if self.binary:
            logger.info(f"[PiperGenerator] Binary found: {self.binary}")
        else:
            logger.warning(
                "[PiperGenerator] Piper binary not found. "
                "TTS will be disabled. Install from: https://github.com/rhasspy/piper/releases"
            )

    # ---- Public API ----

    def is_available(self) -> bool:
        """Return True if the Piper binary is usable."""
        return self.binary is not None

    def generate(
        self,
        text: str,
        speaker: str = "default",
        filename: Optional[str] = None,
    ) -> Optional[str]:
        """
        Synthesize text to speech.

        Args:
            text:     The text to speak.
            speaker:  One of the keys in VOICE_MODEL_MAP ('game_master', etc.)
            filename: Override output filename (default: auto-generated UUID).

        Returns:
            Absolute path to the generated .wav file, or None on failure.
        """
        if not self.is_available():
            return None

        model_path = self._resolve_model(speaker)
        if not model_path:
            return None

        out_filename = filename or f"{speaker}_{uuid.uuid4().hex[:8]}.wav"
        output_path = self.output_dir / out_filename

        try:
            result = subprocess.run(
                [
                    self.binary,
                    "--model", str(model_path),
                    "--output_file", str(output_path),
                ],
                input=text,
                capture_output=True,
                text=True,
                timeout=30,
            )
            if result.returncode != 0:
                logger.error(f"[PiperGenerator] Piper stderr: {result.stderr}")
                return None

            logger.info(f"[PiperGenerator] Generated: {output_path}")
            return str(output_path)

        except subprocess.TimeoutExpired:
            logger.error("[PiperGenerator] Synthesis timed out after 30s")
        except Exception as e:
            logger.error(f"[PiperGenerator] Synthesis failed: {e}")

        return None

    # ---- Private Helpers ----

    def _resolve_binary(self, explicit: Optional[str]) -> Optional[str]:
        """Find the Piper binary via multiple strategies."""
        candidates = []

        # 1. Explicit argument
        if explicit:
            candidates.append(explicit)

        # 2. Environment variable
        env_bin = os.getenv("PIPER_BINARY")
        if env_bin:
            candidates.append(env_bin)

        # 3. Binary next to models dir (common install pattern)
        for name in ("piper.exe", "piper"):
            candidates.append(str(self.models_dir / name))
            candidates.append(str(self.models_dir / ".." / name))

        # 4. PATH search
        path_bin = shutil.which("piper")
        if path_bin:
            candidates.append(path_bin)

        for candidate in candidates:
            if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate

        return None

    def _resolve_model(self, speaker: str) -> Optional[Path]:
        """Find the .onnx model file for a speaker, falling back to 'default'."""
        for key in (speaker.lower(), "default"):
            model_filename = VOICE_MODEL_MAP.get(key)
            if not model_filename:
                continue
            model_path = self.models_dir / model_filename
            if model_path.exists():
                return model_path

        logger.warning(
            f"[PiperGenerator] No model found for speaker '{speaker}'. "
            f"Download from: https://huggingface.co/rhasspy/piper-voices"
        )
        return None

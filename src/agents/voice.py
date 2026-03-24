"""
Voice Agent
===========
AgentScope agent that wraps PiperGenerator for local TTS synthesis.

Input:  Msg with .content = text to speak
        Msg with .metadata.get("speaker") = voice key (game_master, director, etc.)

Output: Msg with .metadata["audio_file"] = filename (relative to VOICE_OUTPUT_DIR)
        Returns a no-op Msg if Piper is unavailable.
"""

import os
import asyncio
from agentscope.agent import AgentBase
from agentscope.message import Msg
from framework.piper_generator import PiperGenerator


class VoiceAgent(AgentBase):
    """
    Generates narration audio via local Piper TTS.
    Fails gracefully if Piper binary or models are not installed.
    """

    def __init__(
        self,
        name: str,
        models_dir: str = "C:/Projects/Small Models/Piper",
        output_dir: str = None,
    ):
        super().__init__()
        self.name = name

        # Resolve output_dir to project data/voice if not supplied
        if output_dir is None:
            output_dir = os.path.join(
                os.path.dirname(__file__), "..", "..", "data", "voice"
            )

        self.generator = PiperGenerator(
            models_dir=models_dir,
            output_dir=os.path.abspath(output_dir),
        )

        if not self.generator.is_available():
            print(
                f"[VoiceAgent] Piper not found — TTS disabled. "
                f"Install from https://github.com/rhasspy/piper/releases "
                f"and place binary in: {models_dir}"
            )

    @property
    def output_dir(self) -> str:
        """Backward-compatible accessor — delegates to the underlying generator."""
        return str(self.generator.output_dir)

    # ---- AgentScope callable protocol ----

    def __call__(self, x: Msg = None) -> Msg:
        """Synchronous entry point (used by run_in_executor in app.py)."""
        text = x.content if x else ""
        speaker = (x.metadata or {}).get("speaker", "default") if x else "default"
        return self._synthesize(text, speaker)

    async def reply(self, x: Msg = None) -> Msg:
        """Async entry point for direct await calls."""
        text = x.content if x else ""
        speaker = (x.metadata or {}).get("speaker", "default") if x else "default"
        # Run blocking synthesis in a thread
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._synthesize, text, speaker)

    # ---- Internal ----

    def _synthesize(self, text: str, speaker: str) -> Msg:
        """Run Piper synthesis and return an appropriate Msg."""
        if not self.generator.is_available():
            return Msg(
                name=self.name,
                content="[TTS unavailable — Piper not installed]",
                role="assistant",
            )

        if not text or not text.strip():
            return Msg(
                name=self.name,
                content="[TTS skipped — empty text]",
                role="assistant",
            )

        output_path = self.generator.generate(text, speaker=speaker)

        if output_path is None:
            return Msg(
                name=self.name,
                content="[TTS failed — check Piper model files]",
                role="assistant",
            )

        filename = os.path.basename(output_path)
        print(f"[VoiceAgent] Generated: {filename}")
        return Msg(
            name=self.name,
            content=f"Generated audio: {filename}",
            role="assistant",
            metadata={"audio_file": filename, "path": output_path},
        )

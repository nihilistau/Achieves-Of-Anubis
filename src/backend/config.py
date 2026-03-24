"""
RaConstruct Configuration
=========================
Single source of truth for all service endpoints and feature flags.

Usage Pattern:
    from backend.config import cfg
    print(cfg.BEAST_API_BASE)

Environment Variables (override defaults):
    BEAST_API_BASE      - LM Studio endpoint (default: localhost via lms link)
    BEAST_MODEL_NAME    - Model name in LM Studio
    BEAST_API_KEY       - API key (not needed for LM Studio local)
    COMFYUI_API_BASE    - ComfyUI server (default: localhost)
    USE_MOCK_LLM        - Set "true" to bypass LLM for offline dev
    PIPER_MODELS_DIR    - Path to Piper TTS model files
"""

import os
from pathlib import Path

class Config:
    # ============================================================
    # Beast (LM Studio) — points to localhost by default.
    # Use `lms link` to transparently bridge to remote Beast Canyon.
    # ============================================================
    BEAST_API_BASE: str = os.getenv("BEAST_API_BASE", "http://127.0.0.1:1234/v1")
    BEAST_MODEL_NAME: str = os.getenv("BEAST_MODEL_NAME", "qwen/qwen3-vl-8b")
    BEAST_API_KEY: str = os.getenv("BEAST_API_KEY", "lm-studio")
    USE_MOCK_LLM: bool = os.getenv("USE_MOCK_LLM", "false").lower() == "true"

    # ============================================================
    # ComfyUI Image Generation
    # ============================================================
    COMFYUI_API_BASE: str = os.getenv("COMFYUI_API_BASE", "http://127.0.0.1:8188")

    # ============================================================
    # CosyVoice TTS (remote GPU synthesis)
    # ============================================================
    COSYVOICE_API_BASE: str = os.getenv("COSYVOICE_API_BASE", "http://127.0.0.1:9233")

    # ============================================================
    # Piper TTS (local CPU synthesis)
    # ============================================================
    PIPER_MODELS_DIR: str = os.getenv(
        "PIPER_MODELS_DIR",
        str(Path(__file__).parent.parent.parent / "models" / "piper")
    )

    # ============================================================
    # Paths (relative to project root)
    # ============================================================
    _ROOT: Path = Path(__file__).parent.parent.parent
    LORE_PATH: str = str(_ROOT / "docs" / "lore" / "legend.md")
    ARTIFACTS_DIR: str = str(_ROOT / "artifacts")
    VOICE_OUTPUT_DIR: str = str(_ROOT / "data" / "voice")
    SAVES_DIR: str = str(_ROOT / "data" / "saves")
    DB_PATH: str = str(_ROOT / "data" / "session.db")

    # ============================================================
    # AgentScope Beast Model Config (pre-built dict for agents)
    # ============================================================
    @property
    def BEAST_CONFIG(self) -> dict:
        if self.USE_MOCK_LLM:
            return {
                "config_name": "mock_llm",
                "model_type": "openai_chat",
                "api_base": "http://localhost:9999/v1",
                "api_key": "mock",
                "model_name": "mock-model",
                "generate_args": {"timeout": 1}
            }
        return {
            "config_name": "local_llm",
            "model_type": "openai_chat",
            "api_base": self.BEAST_API_BASE,
            "api_key": self.BEAST_API_KEY,
            "model_name": self.BEAST_MODEL_NAME,
            "generate_args": {"temperature": 0.7, "max_tokens": 512}
        }


# Singleton instance — import this everywhere
cfg = Config()

"""
Image Generation Agent
========================
AgentScope agent wrapping ComfyUI for local stable diffusion image generation.

Input:  Msg with .content = positive prompt string
Output: Msg with .metadata["image_file"] = filename (relative to artifacts dir)
             .metadata["image_path"] = absolute path to saved PNG

Fails gracefully when ComfyUI is offline.
"""

import os
from agentscope.agent import AgentBase
from agentscope.message import Msg


class ImageGenAgent(AgentBase):
    """
    Generates images via ComfyUI.
    Lazily initialises the generator on first use to avoid crashing
    if ComfyUI is offline at server startup.
    """

    def __init__(self, name: str, base_url: str, output_dir: str):
        super().__init__()
        self.name = name
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # Extract host:port from the full URL
        self._server = base_url.replace("http://", "").replace("https://", "").rstrip("/")

        # Locate the workflow JSON next to the project root
        self._workflow_path = os.path.join(
            os.path.dirname(__file__), "..", "..", "workflows", "generate_Image.json"
        )

        self._generator = None  # Lazy-init on first call

    # ---- AgentScope callable protocol ----

    def __call__(self, x: Msg = None) -> Msg:
        """Synchronous entry point (used via run_in_executor in app.py)."""
        return self._generate(x)

    def reply(self, x: Msg = None) -> Msg:
        """Synchronous reply (AgentBase default)."""
        return self._generate(x)

    # ---- Internal ----

    def _get_generator(self):
        """Lazy-init the ComfyUI generator. Returns None if unavailable."""
        if self._generator is not None:
            return self._generator

        try:
            from framework.comfyui_generator import ImageGenerator
            self._generator = ImageGenerator(
                workflow_path=self._workflow_path,
                server=self._server,
            )
            print(f"[ImageGenAgent] ComfyUI connected at {self._server}")
            return self._generator
        except Exception as e:
            print(f"[ImageGenAgent] ComfyUI unavailable: {e}")
            return None

    def _generate(self, x: Msg) -> Msg:
        prompt = x.content if x else "ancient tomb, eerie lighting"
        negative = "blurry, low quality, watermark, text, modern"

        generator = self._get_generator()
        if generator is None:
            return Msg(
                name=self.name,
                content="[ImageGen unavailable — ComfyUI offline]",
                role="assistant",
            )

        try:
            results = generator.generate(
                positive_prompt=prompt,
                negative_prompt=negative,
            )
            saved_paths = generator.save_images(results, self.output_dir)

            if not saved_paths:
                return Msg(
                    name=self.name,
                    content="[ImageGen returned no images]",
                    role="assistant",
                )

            abs_path = saved_paths[0]
            filename = os.path.basename(abs_path)
            print(f"[ImageGenAgent] Generated: {filename}")

            return Msg(
                name=self.name,
                content=f"Generated image: {filename}",
                role="assistant",
                metadata={
                    "image_file": filename,    # app.py checks this key
                    "image_path": abs_path,    # absolute path for serving
                },
            )
        except Exception as e:
            # Reset generator so next call triggers a reconnect attempt  
            self._generator = None
            return Msg(
                name=self.name,
                content=f"[ImageGen failed: {e}]",
                role="assistant",
            )

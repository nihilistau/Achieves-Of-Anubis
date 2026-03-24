"""
ComfyUI Image Generator
========================
Standalone Python wrapper for ComfyUI workflow execution.
Uses the ComfyUI HTTP API + WebSocket for progress tracking.

This wrapper uses LAZY WebSocket connection — it only connects when generate()
is first called, so importing this module doesn't crash if ComfyUI is offline.
"""

import json
import urllib.request
import urllib.parse
import os
import random
import uuid
import logging

logger = logging.getLogger(__name__)

# websocket-client is optional; connection will fail gracefully if missing
try:
    import websocket
    _WS_AVAILABLE = True
except ImportError:
    _WS_AVAILABLE = False
    logger.warning("[ImageGenerator] websocket-client not installed. ComfyUI disabled.")


class ImageGenerator:
    """
    Wraps a ComfyUI server for text-to-image generation.
    
    Lazy connection: the WebSocket is only established on first generate() call,
    so the agent can be constructed even when ComfyUI is offline.
    """

    def __init__(self, workflow_path: str = None, server: str = "127.0.0.1:8188"):
        self.server_address = server
        self.client_id = str(uuid.uuid4())
        self._ws = None  # Lazy init

        # Load workflow JSON if it exists
        if workflow_path and os.path.exists(workflow_path):
            with open(workflow_path, "r", encoding="utf-8") as f:
                self.workflow = json.load(f)
        else:
            self.workflow = None
            if workflow_path:
                logger.warning(f"[ImageGenerator] Workflow not found: {workflow_path}")

    # ---- Connection Management ----

    def _ensure_connected(self):
        """Connect to ComfyUI WebSocket if not already connected."""
        if not _WS_AVAILABLE:
            raise RuntimeError("websocket-client package not installed. Run: pip install websocket-client")
        if self._ws is None or not self._ws.connected:
            ws_url = f"ws://{self.server_address}/ws?clientId={self.client_id}"
            logger.info(f"[ImageGenerator] Connecting to {ws_url}")
            self._ws = websocket.WebSocket()
            self._ws.connect(ws_url, timeout=5)

    # ---- Core API ----

    def generate(
        self,
        positive_prompt: str,
        negative_prompt: str = "",
        steps: int = 20,
        cfg: float = 7.0,
    ) -> list:
        """
        Submit a prompt to ComfyUI and wait for images.
        
        Returns:
            List of dicts: [{"filename": str, "data": bytes}, ...]
        """
        if not self.workflow:
            raise ValueError("No ComfyUI workflow loaded.")

        self._ensure_connected()

        workflow = json.loads(json.dumps(self.workflow))  # Deep copy
        self._inject_prompts(workflow, positive_prompt, negative_prompt)

        prompt_id = self._queue_prompt(workflow)["prompt_id"]
        return self._track_progress(prompt_id)

    def save_images(self, result_files: list, output_dir: str) -> list:
        """Save generated image bytes to disk. Returns list of saved paths."""
        os.makedirs(output_dir, exist_ok=True)
        saved_paths = []
        for img in result_files:
            path = os.path.join(output_dir, img["filename"])
            with open(path, "wb") as f:
                f.write(img["data"])
            saved_paths.append(path)
        return saved_paths

    # ---- Internal helpers ----

    def _inject_prompts(self, workflow: dict, positive: str, negative: str):
        """Inject prompts + random seed into standard ComfyUI workflow nodes."""
        # Positive prompt — try user's workflow node 86, fallback to default node 6
        for node_id in ("86", "6"):
            if node_id in workflow and "text" in workflow[node_id].get("inputs", {}):
                workflow[node_id]["inputs"]["text"] = positive
                break

        # Negative prompt — try user's node 4, fallback to 7
        for node_id in ("4", "7"):
            node = workflow.get(node_id, {})
            if "text" in node.get("inputs", {}):
                node["inputs"]["text"] = negative
                break

        # Randomise seed across common sampler node IDs
        for node_id in ("5", "3", "16"):
            node = workflow.get(node_id, {})
            if "seed" in node.get("inputs", {}):
                node["inputs"]["seed"] = random.randint(1, 1_000_000_000_000)

    def _queue_prompt(self, prompt_workflow: dict) -> dict:
        payload = json.dumps(
            {"prompt": prompt_workflow, "client_id": self.client_id}
        ).encode("utf-8")
        req = urllib.request.Request(
            f"http://{self.server_address}/prompt", data=payload
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())

    def _track_progress(self, prompt_id: str) -> list:
        """Wait for execution completion via WebSocket messages."""
        while True:
            out = self._ws.recv()
            if isinstance(out, str):
                message = json.loads(out)
                if message.get("type") == "executing":
                    data = message.get("data", {})
                    if data.get("node") is None and data.get("prompt_id") == prompt_id:
                        break  # Done

        # Fetch output images from history
        with urllib.request.urlopen(
            f"http://{self.server_address}/history/{prompt_id}", timeout=10
        ) as resp:
            history = json.loads(resp.read())

        result_files = []
        outputs = history.get(prompt_id, {}).get("outputs", {})
        for node_output in outputs.values():
            for image in node_output.get("images", []):
                image_data = self._fetch_image(
                    image["filename"], image["subfolder"], image["type"]
                )
                result_files.append({"filename": image["filename"], "data": image_data})

        return result_files

    def _fetch_image(self, filename: str, subfolder: str, folder_type: str) -> bytes:
        params = urllib.parse.urlencode(
            {"filename": filename, "subfolder": subfolder, "type": folder_type}
        )
        with urllib.request.urlopen(
            f"http://{self.server_address}/view?{params}", timeout=10
        ) as resp:
            return resp.read()

import json
import urllib.request
import urllib.parse
import time
import os
from agentscope.agent import AgentBase
from agentscope.message import Msg

class ImageGenAgent(AgentBase):
    """
    Agent responsible for generating images via ComfyUI.
    """
    def __init__(self, name: str, base_url: str, output_dir: str):
        super().__init__()
        self.name = name
        self.base_url = base_url
        self.output_dir = output_dir
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def queue_prompt(self, prompt_workflow):
        p = {"prompt": prompt_workflow}
        data = json.dumps(p).encode("utf-8")
        req = urllib.request.Request(f"{self.base_url}/prompt", data=data)
        return json.loads(urllib.request.urlopen(req).read())

    def get_image(self, filename, subfolder, folder_type):
        data = {"filename": filename, "subfolder": subfolder, "type": folder_type}
        url_values = urllib.parse.urlencode(data)
        with urllib.request.urlopen(f"{self.base_url}/view?{url_values}") as response:
            return response.read()

    def get_history(self, prompt_id):
        with urllib.request.urlopen(f"{self.base_url}/history/{prompt_id}") as response:
            return json.loads(response.read())

    def generate_image(self, positive_prompt: str, negative_prompt: str = ""):
        # Load template workflow (hardcoded basic for now or load from file)
        # This is a simplified example. In reality, we"d load a robust JSON.
        workflow = self._get_basic_workflow(positive_prompt, negative_prompt)
        
        try:
            prompt_id = self.queue_prompt(workflow)["prompt_id"]
            
            # Polling for completion (simplified)
            while True:
                history = self.get_history(prompt_id)
                if prompt_id in history:
                    break
                time.sleep(1)
            
            # Retrieve image
            outputs = history[prompt_id]["outputs"]
            for node_id in outputs:
                node_output = outputs[node_id]
                if "images" in node_output:
                    for image in node_output["images"]:
                        image_data = self.get_image(image["filename"], image["subfolder"], image["type"])
                        
                        # Save locally
                        local_filename = f"{prompt_id}_{image["filename"]}"
                        local_path = os.path.join(self.output_dir, local_filename)
                        with open(local_path, "wb") as f:
                            f.write(image_data)
                        
                        return local_path
                        
        except Exception as e:
            return f"Image generation failed: {e}"

    def _get_basic_workflow(self, positive, negative):
        # This returns a minimal ComfyUI workflow JSON structure
        # In a real scenario, read this from a .json file
        return {
            "3": {
                "inputs": {
                    "seed": 156680208700286,
                    "steps": 20,
                    "cfg": 8,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1,
                    "model": ["4", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["5", 0]
                },
                "class_type": "KSampler"
            },
            "4": {
                "inputs": {
                    "ckpt_name": "v1-5-pruned-emaonly.ckpt"
                },
                "class_type": "CheckpointLoaderSimple"
            },
            "5": {
                "inputs": {
                    "width": 512,
                    "height": 512,
                    "batch_size": 1
                },
                "class_type": "EmptyLatentImage"
            },
            "6": {
                "inputs": {
                    "text": positive,
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode"
            },
            "7": {
                "inputs": {
                    "text": negative,
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode"
            },
            "8": {
                "inputs": {
                    "samples": ["3", 0],
                    "vae": ["4", 2]
                },
                "class_type": "VAEDecode"
            },
            "9": {
                "inputs": {
                    "filename_prefix": "ComfyUI"
                },
                "class_type": "SaveImage"
            }
        }

    def reply(self, x: Msg = None) -> Msg:
        # Generate based on content
        prompt = x.content
        path = self.generate_image(prompt)
        return Msg(name=self.name, content=f"Image generated at: {path}", role="assistant")


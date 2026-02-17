import os
import requests
import json
from agentscope.agent import AgentBase
from agentscope.message import Msg

class VoiceAgent(AgentBase):
    """
    Agent responsible for generating speech via CosyVoice (or other TTS).
    It receives text and character metadata, and sends it to the TTS engine.
    """
    def __init__(self, name: str, tts_url: str = "http://localhost:9233"):
        super().__init__()
        self.name = name
        self.tts_url = tts_url
        self.default_speaker = "default" 
        
    def reply(self, x: Msg = None) -> Msg:
        """
        Input: Msg content is the text to speak.
               Msg metadata may contain 'speaker' or 'emotion'.
        """
        text = x.content
        speaker = x.metadata.get("speaker", self.default_speaker)
        
        # In a real implementation, this would make a request to the TTS server
        # For now, we mock the log or print it
        
        print(f"[VoiceAgent] Speaking as {speaker}: {text}")
        
        # TODO: Implement actual API call to CosyVoice
        # payload = {"text": text, "speaker": speaker, "stream": True}
        # requests.post(f"{self.tts_url}/tts", json=payload)
        
        return Msg(name=self.name, content=f"Spoke: {text[:20]}...", role="assistant")

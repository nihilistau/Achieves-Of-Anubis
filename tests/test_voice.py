import os
import pytest
from agentscope.message import Msg
from agents.voice import VoiceAgent

@pytest.mark.asyncio
async def test_piper_synthesis():
    # Note: This test requires the Piper models at C:\Projects\Small Models\Piper
    # and the piper-tts wheel to be installed.
    voice_agent = VoiceAgent(name="Voice", models_dir="C:/Projects/Small Models/Piper")
    
    # Text to speak
    text = "The shadows grow long in the chamber of Ra."
    msg = Msg(name="Director", content=text, role="user", metadata={"speaker": "director"})
    
    # Trigger synthesis
    response = await voice_agent.reply(msg)
    
    # Verify results
    assert "Generated audio" in response.content
    audio_file = response.metadata.get("audio_file")
    assert audio_file is not None
    
    # Check if file exists on disk
    output_path = os.path.join(voice_agent.output_dir, audio_file)
    assert os.path.exists(output_path)
    assert os.path.getsize(output_path) > 0
    
    print(f"Test Successful. Output: {output_path}")

if __name__ == "__main__":
    test_piper_synthesis()

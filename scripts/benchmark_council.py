import sys
import os
import asyncio
import time

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from framework.council import ScarabCouncil
from game.scarab_engine import GameState
from framework.lore import LoreManager

async def run_benchmark():
    print("Initializing Benchmark...")
    # Initialize council
    council = ScarabCouncil()
    
    # We don't want to actually connect to ComfyUI for benchmarking the LLM
    print("Council built. Generating synthetic game states...")
    
    # 5 Mock states representing a player moving around an empty dungeon
    mock_states = []
    base_state = GameState()
    for i in range(5):
        s = GameState()
        s.pos = [i, 0]
        s.history = [f"System: Player moved EAST to {i}, 0"]
        mock_states.append(s)
        
    print(f"Executing {len(mock_states)} iterations...")
    outcomes = []
    
    start_time = time.time()
    for idx, state in enumerate(mock_states):
        print(f"\n--- Iteration {idx + 1} ---")
        try:
            # We bypass the web socket and just call the async generator directly
            # _deliberate_multi_agent yields tokens, we just want to drain it
            response_text = ""
            async for chunk in council._deliberate_multi_agent("player moved", state):
                response_text += chunk
                
            print(f"Generated {len(response_text)} chars of narrative.")
            # At this point, the EvaluatorAgent has logged to session_store
            outcomes.append("SUCCESS")
            
        except Exception as e:
            print(f"Iteration failed: {e}")
            outcomes.append("FAILED")
            
    elapsed = time.time() - start_time
    print(f"\n=== Benchmark Complete ===")
    print(f"Total time: {elapsed:.2f}s")
    print(f"Average time per loop: {elapsed/len(mock_states):.2f}s")
    print(f"Success rate: {outcomes.count('SUCCESS')}/{len(mock_states)}")

if __name__ == "__main__":
    asyncio.run(run_benchmark())

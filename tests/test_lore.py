import os
import pytest
import shutil
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))
from framework.lore import LoreManager

@pytest.fixture(scope="module")
def temp_lore():
    """Create a temporary LoreManager."""
    test_db_dir = os.path.join(os.path.dirname(__file__), 'test_lore_db')
    if os.path.exists(test_db_dir):
        shutil.rmtree(test_db_dir)
        
    lm = LoreManager(data_dir=test_db_dir)
    # Don't set openai client, let it gracefully fallback to keyword search
    yield lm
    
    # Cleanup
    if os.path.exists(test_db_dir):
        try:
            shutil.rmtree(test_db_dir)
        except PermissionError:
            pass

def test_rag_retrieval(temp_lore):
    """Verify that retrieval correctly surfaces injected content."""
    
    # 1. Inject a synthetic document
    temp_lore.add_entry(
        title="The Legendary Test Sword",
        content="Forged in the fires of the CI/CD pipeline, this sword glows green when builds pass.",
        tags=["test_marker_99xyz", "weapon"]
    )
    
    # 2. Add some noise
    for i in range(5):
        temp_lore.add_entry(
            title=f"Boring rock {i}",
            content="Just a grey stone.",
            tags=["environment"]
        )
    
    # 3. Retrieve
    results = temp_lore.retrieve("CI/CD pipeline weapon", limit=1)
    
    assert len(results) > 0
    assert "test_marker_99xyz" in results[0].tags
    assert "CI/CD" in results[0].content

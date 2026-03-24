"""
Lore Seed Loader
================
Bulk-ingests all markdown files from `docs/lore/` into the RAG vector store.

Run once after adding new lore documents, or after clearing the vector store.
Also seeds the flashcard knowledge base from user/flashcards.csv.

Usage:
    python scripts/seed_lore.py
"""

import sys
import os
import csv
import re
from pathlib import Path

# Path setup
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from backend.config import cfg
from framework.lore import LORE_MANAGER


LORE_DIR = ROOT / "docs" / "lore"
FLASHCARD_FILES = [
    ROOT / "user" / "flashcards.csv",
    ROOT / "user" / "flashcards (1).csv",
]


def chunk_markdown(text: str, max_chars: int = 1500) -> list[dict]:
    """
    Split a markdown document into semantic chunks at heading boundaries.
    Each chunk is a dict: {title, content, tags}
    """
    chunks = []
    # Split on ## or ### headings
    sections = re.split(r'\n(?=#{2,3} )', text)
    
    for section in sections:
        if not section.strip() or len(section.strip()) < 50:
            continue
        
        # Extract the heading as title
        lines = section.strip().splitlines()
        heading = lines[0].lstrip('#').strip() if lines else "General"
        content = "\n".join(lines[1:]).strip()
        
        if not content:
            continue
        
        # If still too long, split into sub-chunks
        if len(content) > max_chars:
            for i in range(0, len(content), max_chars):
                chunks.append({
                    "title": f"{heading} (part {i // max_chars + 1})",
                    "content": content[i:i + max_chars],
                    "tags": ["lore", "markdown"]
                })
        else:
            chunks.append({
                "title": heading,
                "content": content,
                "tags": ["lore", "markdown"]
            })
    
    return chunks


def seed_lore_docs():
    """Ingest all markdown files from docs/lore/ into the vector store."""
    print(f"\n[LoreSeed] Scanning {LORE_DIR} ...")
    
    lore_files = list(LORE_DIR.glob("*.md"))
    if not lore_files:
        print("[LoreSeed] No markdown files found.")
        return
    
    total_chunks = 0
    for lore_file in lore_files:
        print(f"[LoreSeed] Processing: {lore_file.name}")
        text = lore_file.read_text(encoding="utf-8")
        chunks = chunk_markdown(text)
        
        # Use filename as tag
        file_tag = lore_file.stem.replace("_", " ")
        
        for chunk in chunks:
            chunk["tags"].append(file_tag)
            LORE_MANAGER.add_entry(
                title=chunk["title"],
                content=chunk["content"],
                tags=chunk["tags"],
                author_id="seed_loader"
            )
            total_chunks += 1
        
        print(f"  → {len(chunks)} chunks ingested from {lore_file.name}")
    
    print(f"\n[LoreSeed] Done. Total chunks: {total_chunks}")


def seed_flashcards():
    """Ingest Q/A flashcards from CSV files as lore definitions."""
    print("\n[FlashcardSeed] Loading flashcard knowledge base ...")
    
    total = 0
    for fc_file in FLASHCARD_FILES:
        if not fc_file.exists():
            print(f"[FlashcardSeed] Not found: {fc_file}")
            continue
        
        print(f"[FlashcardSeed] Processing: {fc_file.name}")
        with open(fc_file, newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            count = 0
            for row in reader:
                if len(row) < 2:
                    continue
                question, answer = row[0].strip(), row[1].strip()
                # Skip header rows or empty
                if not question or question.lower().startswith("term:"):
                    # Treat "Term: X" pattern as definition entries
                    if question.lower().startswith("term:"):
                        term = question[5:].strip()
                        LORE_MANAGER.add_entry(
                            title=term,
                            content=answer,
                            tags=["definition", "flashcard"],
                            author_id="seed_flashcards"
                        )
                        count += 1
                    continue
                
                # Regular Q/A — store as a lore entry
                content = f"Q: {question}\nA: {answer}"
                LORE_MANAGER.add_entry(
                    title=question[:80],
                    content=content,
                    tags=["flashcard", "knowledge"],
                    author_id="seed_flashcards"
                )
                count += 1
            
            print(f"  → {count} entries from {fc_file.name}")
            total += count
    
    print(f"\n[FlashcardSeed] Done. Total: {total} entries")


if __name__ == "__main__":
    # Wire the lore manager to localhost Beast BEFORE adding entries
    LORE_MANAGER.set_config(cfg.BEAST_API_BASE)
    
    print("=" * 50)
    print("  RaConstruct Lore Seed Loader")
    print("=" * 50)
    
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    
    if mode in ("all", "lore"):
        seed_lore_docs()
    
    if mode in ("all", "flashcards"):
        seed_flashcards()
    
    print(f"\n[Done] Total entries in vector store: {len(LORE_MANAGER.entries)}")

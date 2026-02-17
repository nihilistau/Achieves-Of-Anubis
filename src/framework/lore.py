import json
import os
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
import uuid
import requests
import numpy as np

# Beast Configuration
BEAST_EMBEDDING_URL = "http://192.168.8.150:1234/v1/embeddings"

@dataclass
class LoreEntry:
    id: str
    title: str
    content: str
    tags: List[str]
    author_id: str = "system"
    timestamp: float = 0.0
    embedding: List[float] = field(default_factory=list)

@dataclass
class WriterPersona:
    id: str
    name: str
    style: str  # e.g., "Lovecraftian", "Clinical", "Flowery", "Minimalist"
    description: str

class LoreManager:
    def __init__(self, data_dir: str = "data/lore"):
        self.data_dir = data_dir
        self.entries: List[LoreEntry] = []
        self.writers: List[WriterPersona] = []
        self.embedding_url = BEAST_EMBEDDING_URL # Default
        self.use_mock = False

        # Ensure directory exists
        os.makedirs(data_dir, exist_ok=True)
        
        # Default Writers
        self.writers.append(WriterPersona("w_lovecraft", "H.P. Lovecraft", "Lovecraftian", "Obsessed with cosmic horror and the unknown."))
        self.writers.append(WriterPersona("w_hemingway", "Ernest Hemingway", "Minimalist", "Short, punchy sentences. Focus on action."))
        self.writers.append(WriterPersona("w_tolkien", "J.R.R. Tolkien", "High Fantasy", "Detailed descriptions of history and lineage."))
        self.writers.append(WriterPersona("w_system", "System", "Neutral", "Objective reporting."))

        # Load initial lore (or use defaults if empty)
        self.load_lore()

    def set_config(self, embedding_url: str, use_mock: bool = False):
        self.embedding_url = embedding_url
        self.use_mock = use_mock

    def _get_embedding(self, text: str) -> List[float]:
        """Fetch embedding from the Beast (LM Studio)"""
        if self.use_mock:
            # Mock embedding (random vector of size 768)
            return list(np.random.rand(768))

        try:
            payload = {
                "input": text,
                "model": "text-embedding-nomic-embed-text-v1.5" # Default or any loaded model
            }
            response = requests.post(self.embedding_url, json=payload, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if "data" in data and len(data["data"]) > 0:
                    return data["data"][0]["embedding"]
        except Exception as e:
            print(f"Embedding Error: {e}")
        return []

    def load_lore(self):
        filepath = os.path.join(self.data_dir, "lore_db.json")
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r') as f:
                    data = json.load(f)
                    # Convert dicts back to LoreEntry
                    self.entries = [LoreEntry(**e) for e in data]
            except Exception as e:
                print(f"Error loading lore: {e}")
        else:
            # Seed with defaults
            self.add_entry("The Tomb of Ra-Khet", """The tomb was built in the 4th Dynasty, though its architecture suggests influences far older. Whispers speak of the "Star-Born", entities that descended upon the sands before the first Pharoah. Ra-Khet, a high priest of the forbidden cult of the Void Sun, sought to harness their power.

He was sealed alive within this labyrinth, along with his followers. They did not die. They changed.

## The Curse
"Those who disturb the dust of the Void shall become dust themselves, but their souls shall wander the geometric halls forever."

## Key Locations
- **The Obsidian Hall**: Where the first ritual took place.
- **The Mirror Pool**: A pool of liquid mercury that reflects not the face, but the sins.
- **The Silent Library**: Scrolls written in skin that scream when read.""", ["history", "location"])
            
            self.add_entry("The Hollow Ones", """Former priests, now husk-like entities that weep black oil. They are blind but hear the beating of a heart from miles away.""", ["bestiary", "enemy"])
            
            self.add_entry("Sand Blast", """Summons a wave of abrasive sand. Effective against flesh, useless against stone constructs.""", ["spell", "magic"])

    def save_lore(self):
        filepath = os.path.join(self.data_dir, "lore_db.json")
        data = [vars(e) for e in self.entries]
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

    def add_entry(self, title: str, content: str, tags: List[str], author_id: str = "system") -> LoreEntry:
        # Generate embedding for the content + title + tags
        full_text = f"{title} {content} {' '.join(tags)}"
        vec = self._get_embedding(full_text)
        
        entry = LoreEntry(
            id=str(uuid.uuid4()),
            title=title,
            content=content,
            tags=tags,
            author_id=author_id,
            embedding=vec
        )
        self.entries.append(entry)
        self.save_lore()
        return entry

    def retrieve(self, query: str, limit: int = 3) -> List[LoreEntry]:
        # Try vector search first
        query_vec = self._get_embedding(query)
        
        if query_vec and len(self.entries) > 0 and self.entries[0].embedding:
            # Vector Search (Cosine Similarity)
            scores = []
            q_v = np.array(query_vec)
            q_norm = np.linalg.norm(q_v)
            
            if q_norm == 0:
                return [] # Should not happen
                
            for entry in self.entries:
                if not entry.embedding:
                    continue
                e_v = np.array(entry.embedding)
                e_norm = np.linalg.norm(e_v)
                if e_norm > 0:
                    similarity = np.dot(q_v, e_v) / (q_norm * e_norm)
                    scores.append((similarity, entry))
            
            # Sort by similarity desc
            scores.sort(key=lambda x: x[0], reverse=True)
            return [r[1] for r in scores[:limit]]
            
        else:
            # Fallback to keyword search
            print("Fallback to keyword search (No embeddings available)")
            query_terms = query.lower().split()
            results = []
            
            for entry in self.entries:
                score = 0
                text = (entry.title + " " + entry.content + " " + " ".join(entry.tags)).lower()
                for term in query_terms:
                    if term in text:
                        score += 1
                
                if score > 0:
                    results.append((score, entry))
            
            # Sort by score desc
            results.sort(key=lambda x: x[0], reverse=True)
            return [r[1] for r in results[:limit]]

    def get_writer(self, writer_id: str) -> Optional[WriterPersona]:
        for w in self.writers:
            if w.id == writer_id:
                return w
        return None

# Singleton instance
LORE_MANAGER = LoreManager()

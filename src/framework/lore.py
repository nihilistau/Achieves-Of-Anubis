"""
Lore Manager
============
RAG-backed database for game lore, echoes, bestiary, spells, and player history.

Key features:
  - Vector search (cosine similarity) with keyword fallback
  - Persistent JSON storage
  - Token eviction: enforces a max entry cap, evicting oldest non-protected entries
    so context windows don't bloat during long sessions

Usage:
    from framework.lore import LORE_MANAGER, LoreEntry

    # Add a new entry (either signature is accepted):
    LORE_MANAGER.add_entry(entry)                              # LoreEntry object
    LORE_MANAGER.add_entry("Title", "Content...", ["tag"])     # positional args

    # Retrieve top-k by semantic similarity (keyword fallback if no embeddings):
    results = LORE_MANAGER.retrieve("curse ritual", top_k=3)
"""

import json
import os
import time
from typing import List, Optional, Union
from dataclasses import dataclass, field
import uuid
import numpy as np
from openai import OpenAI

# Beast configuration — pulled from centralized config
from backend.config import cfg
BEAST_BASE_URL = cfg.BEAST_API_BASE

# Maximum number of entries kept in memory / on disk.
# When the cap is exceeded, the oldest non-protected entries are evicted.
# "Protected" tags include core lore that should never be dropped.
MAX_LORE_ENTRIES: int = 500
PROTECTED_TAGS: frozenset = frozenset({"history", "location", "bestiary", "spell", "magic"})


@dataclass
class LoreEntry:
    id: str
    title: str
    content: str
    tags: List[str]
    author_id: str = "system"
    timestamp: float = field(default_factory=time.time)
    embedding: List[float] = field(default_factory=list)


@dataclass
class WriterPersona:
    id: str
    name: str
    style: str       # e.g. "Lovecraftian", "Clinical", "Flowery", "Minimalist"
    description: str


class LoreManager:
    def __init__(self, data_dir: str = "data/lore", max_entries: int = MAX_LORE_ENTRIES):
        self.data_dir = data_dir
        self.max_entries = max_entries
        self.entries: List[LoreEntry] = []
        self.writers: List[WriterPersona] = []
        self.base_url = BEAST_BASE_URL
        self.use_mock = False
        self.client = None

        os.makedirs(data_dir, exist_ok=True)

        # Default Writers
        self.writers = [
            WriterPersona("w_lovecraft", "H.P. Lovecraft", "Lovecraftian",
                          "Obsessed with cosmic horror and the unknown."),
            WriterPersona("w_hemingway", "Ernest Hemingway", "Minimalist",
                          "Short, punchy sentences. Focus on action."),
            WriterPersona("w_tolkien", "J.R.R. Tolkien", "High Fantasy",
                          "Detailed descriptions of history and lineage."),
            WriterPersona("w_system", "System", "Neutral", "Objective reporting."),
        ]

        self.load_lore()

    # ---- Configuration ----

    def set_config(self, base_url: str, use_mock: bool = False):
        self.base_url = base_url
        self.use_mock = use_mock
        if not use_mock:
            self.client = OpenAI(base_url=base_url, api_key="lm-studio")

    # ---- Core API ----

    def add_entry(
        self,
        title_or_entry: Union[str, "LoreEntry"] = None,
        content: str = "",
        tags: List[str] = None,
        author_id: str = "system",
        # keyword alias for the positional 'title' arg (backward compat)
        title: str = None,
    ) -> "LoreEntry":
        """
        Add a LoreEntry to the database.

        Calling conventions:
            add_entry(LoreEntry(...))                      # pre-built entry
            add_entry("Title", "Content", [...])           # positional args
            add_entry(title="T", content="C", tags=[...])  # keyword args
        """
        # Resolve the title/entry argument
        if title_or_entry is None and title is not None:
            title_or_entry = title

        if isinstance(title_or_entry, LoreEntry):
            entry = title_or_entry
            if not entry.embedding:
                full_text = f"{entry.title} {entry.content} {' '.join(entry.tags)}"
                entry.embedding = self._get_embedding(full_text)
        else:
            # Positional / keyword string signature
            resolved_title = title_or_entry or ""
            tags = tags or []
            full_text = f"{resolved_title} {content} {' '.join(tags)}"
            vec = self._get_embedding(full_text)
            entry = LoreEntry(
                id=str(uuid.uuid4()),
                title=resolved_title,
                content=content,
                tags=tags,
                author_id=author_id,
                timestamp=time.time(),
                embedding=vec,
            )

        if not entry.timestamp:
            entry.timestamp = time.time()

        self.entries.append(entry)
        self._evict_if_needed()
        self.save_lore()
        return entry

    def retrieve(self, query: str, top_k: int = 3, limit: int = None) -> List[LoreEntry]:
        """
        Retrieve the most relevant lore entries for a query.

        Args:
            query:  The search string.
            top_k:  Number of results to return.
            limit:  Alias for top_k (backward compatibility).
        """
        n = limit if limit is not None else top_k
        query_vec = self._get_embedding(query)

        if query_vec and self.entries and self.entries[0].embedding:
            # Vector search (cosine similarity)
            q_v = np.array(query_vec)
            q_norm = np.linalg.norm(q_v)
            if q_norm == 0:
                return []

            scores = []
            for entry in self.entries:
                if not entry.embedding:
                    continue
                e_v = np.array(entry.embedding)
                e_norm = np.linalg.norm(e_v)
                if e_norm > 0:
                    sim = np.dot(q_v, e_v) / (q_norm * e_norm)
                    scores.append((sim, entry))

            scores.sort(key=lambda x: x[0], reverse=True)
            return [r[1] for r in scores[:n]]

        else:
            # Keyword fallback
            print("Fallback to keyword search (No embeddings available)")
            query_terms = query.lower().split()
            results = []
            for entry in self.entries:
                text = (entry.title + " " + entry.content + " " + " ".join(entry.tags)).lower()
                score = sum(1 for term in query_terms if term in text)
                if score > 0:
                    results.append((score, entry))

            results.sort(key=lambda x: x[0], reverse=True)
            return [r[1] for r in results[:n]]

    def get_writer(self, writer_id: str) -> Optional[WriterPersona]:
        for w in self.writers:
            if w.id == writer_id:
                return w
        return None

    # ---- Persistence ----

    def load_lore(self):
        filepath = os.path.join(self.data_dir, "lore_db.json")
        if os.path.exists(filepath):
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)
                self.entries = [LoreEntry(**e) for e in data]
            except Exception as e:
                print(f"Error loading lore: {e}")
        else:
            # Seed with default world lore
            self.add_entry(
                "The Tomb of Ra-Khet",
                (
                    "The tomb was built in the 4th Dynasty, though its architecture suggests influences "
                    "far older. Whispers speak of the \"Star-Born\", entities that descended upon the sands "
                    "before the first Pharoah. Ra-Khet, a high priest of the forbidden cult of the Void Sun, "
                    "sought to harness their power.\n\nHe was sealed alive within this labyrinth, along with "
                    "his followers. They did not die. They changed.\n\n## The Curse\n\"Those who disturb the "
                    "dust of the Void shall become dust themselves, but their souls shall wander the geometric "
                    "halls forever.\"\n\n## Key Locations\n- **The Obsidian Hall**: Where the first ritual "
                    "took place.\n- **The Mirror Pool**: A pool of liquid mercury that reflects not the face, "
                    "but the sins.\n- **The Silent Library**: Scrolls written in skin that scream when read."
                ),
                ["history", "location"],
            )
            self.add_entry(
                "The Hollow Ones",
                "Former priests, now husk-like entities that weep black oil. They are blind but "
                "hear the beating of a heart from miles away.",
                ["bestiary", "enemy"],
            )
            self.add_entry(
                "Sand Blast",
                "Summons a wave of abrasive sand. Effective against flesh, useless against stone constructs.",
                ["spell", "magic"],
            )

    def save_lore(self):
        filepath = os.path.join(self.data_dir, "lore_db.json")
        data = [vars(e) for e in self.entries]
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)

    # ---- Token Eviction ----

    def _evict_if_needed(self):
        """
        Enforce the max-entries cap by evicting the oldest unprotected entries.

        Protected entries (core lore, bestiary, spells) are never evicted.
        Player echoes and other transient entries are evicted oldest-first.
        """
        if len(self.entries) <= self.max_entries:
            return

        evict_count = len(self.entries) - self.max_entries

        # Collect eviction candidates: entries without any protected tags, oldest first
        candidates = [
            (i, e) for i, e in enumerate(self.entries)
            if not PROTECTED_TAGS.intersection(set(e.tags))
        ]
        # Sort by timestamp ascending (oldest first)
        candidates.sort(key=lambda x: x[1].timestamp)

        # Collect indices to remove
        to_remove = {candidates[i][0] for i in range(min(evict_count, len(candidates)))}

        if to_remove:
            evicted = len(to_remove)
            self.entries = [e for i, e in enumerate(self.entries) if i not in to_remove]
            print(f"[LoreManager] Evicted {evicted} old entries (cap={self.max_entries})")

    # ---- Embeddings ----

    def _get_embedding(self, text: str) -> List[float]:
        if self.use_mock:
            return list(np.random.rand(768))

        if not self.client:
            self.client = OpenAI(base_url=self.base_url, api_key="lm-studio")

        try:
            text = text.replace("\n", " ")
            response = self.client.embeddings.create(
                input=[text],
                model="text-embedding-nomic-embed-text-v1.5",
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Embedding Error: {e}")
        return []


# Singleton instance — import this everywhere
LORE_MANAGER = LoreManager()

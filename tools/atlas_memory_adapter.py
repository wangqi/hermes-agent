#!/usr/bin/env python3
"""
Atlas Memory Adapter - Backend for Hermes persistent memory

Provides a MemoryStore-compatible interface backed by Atlas Memory service.
Supports both local file fallback and Atlas Memory as the primary backend.
"""

import json
import logging
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
import requests

logger = logging.getLogger(__name__)

# Where local memory files live (fallback/sync)
MEMORY_DIR = Path(os.getenv("HERMES_HOME", Path.home() / ".hermes")) / "memories"
ENTRY_DELIMITER = "\n§\n"


class AtlasMemoryClient:
    """HTTP client for Atlas Memory service."""
    
    def __init__(self, base_url: str = "http://127.0.0.1:6420", timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
    
    def health_check(self) -> bool:
        """Check if Atlas Memory service is healthy."""
        try:
            resp = requests.get(f"{self.base_url}/health", timeout=self.timeout)
            return resp.status_code == 200
        except Exception as e:
            logger.debug(f"Atlas health check failed: {e}")
            return False
    
    def store(self, content: str, title: str = None, labels: List[str] = None) -> Optional[str]:
        """Store a memory entry. Returns memory ID on success."""
        try:
            payload = {"content": content}
            if title:
                payload["title"] = title[:200]  # Atlas limit
            if labels:
                payload["labels"] = labels
            
            resp = requests.post(
                f"{self.base_url}/memories",
                json=payload,
                timeout=self.timeout
            )
            if resp.status_code == 200:
                return resp.json().get("id")
            logger.warning(f"Atlas store failed: {resp.status_code} {resp.text}")
        except Exception as e:
            logger.warning(f"Atlas store error: {e}")
        return None
    
    def search(self, query: str, top_k: int = 10, labels: List[str] = None) -> List[Dict]:
        """Search memories semantically."""
        try:
            payload = {"query": query, "top_k": top_k}
            if labels:
                payload["labels"] = labels
            
            resp = requests.post(
                f"{self.base_url}/memories/search",
                json=payload,
                timeout=self.timeout
            )
            if resp.status_code == 200:
                return resp.json().get("results", [])
        except Exception as e:
            logger.warning(f"Atlas search error: {e}")
        return []
    
    def get(self, memory_id: str) -> Optional[Dict]:
        """Get a specific memory by ID."""
        try:
            resp = requests.get(
                f"{self.base_url}/memories/{memory_id}",
                timeout=self.timeout
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            logger.warning(f"Atlas get error: {e}")
        return None
    
    def list_memories(self, limit: int = 100, labels: List[str] = None) -> List[Dict]:
        """List memories, optionally filtered by labels."""
        try:
            params = {"limit": limit}
            if labels:
                params["labels"] = ",".join(labels)
            
            resp = requests.get(
                f"{self.base_url}/memories",
                params=params,
                timeout=self.timeout
            )
            if resp.status_code == 200:
                return resp.json().get("memories", [])
        except Exception as e:
            logger.warning(f"Atlas list error: {e}")
        return []
    
    def delete(self, memory_id: str) -> bool:
        """Delete a memory by ID."""
        try:
            resp = requests.delete(
                f"{self.base_url}/memories/{memory_id}",
                timeout=self.timeout
            )
            return resp.status_code == 200
        except Exception as e:
            logger.warning(f"Atlas delete error: {e}")
        return False
    
    def stats(self) -> Dict:
        """Get memory statistics."""
        try:
            resp = requests.get(f"{self.base_url}/memories/stats", timeout=self.timeout)
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            logger.warning(f"Atlas stats error: {e}")
        return {"count": 0, "embedded": 0}


class AtlasMemoryStore:
    """
    Memory store backed by Atlas Memory service.
    
    Provides the same interface as MemoryStore but uses Atlas Memory
    for semantic search and scalable storage.
    
    Features:
    - Semantic search across all memories
    - Label-based categorization (hermes-memory, hermes-user)
    - Optional sync to local files for backup
    - Automatic fallback to local if Atlas is unavailable
    """
    
    # Label prefixes for Hermes memory types
    MEMORY_LABEL = "hermes-memory"
    USER_LABEL = "hermes-user"
    
    def __init__(
        self,
        atlas_base_url: str = "http://127.0.0.1:6420",
        memory_char_limit: int = 10000,  # Atlas has more capacity
        user_char_limit: int = 5000,
        sync_to_local: bool = True,
    ):
        self.atlas = AtlasMemoryClient(base_url=atlas_base_url)
        self.memory_char_limit = memory_char_limit
        self.user_char_limit = user_char_limit
        self.sync_to_local = sync_to_local
        
        # Local cache for system prompt injection
        self._memory_entries: List[str] = []
        self._user_entries: List[str] = []
        self._system_prompt_snapshot: Dict[str, str] = {"memory": "", "user": ""}
        self._atlas_available = False
    
    def load_from_disk(self):
        """Load memories from Atlas (primary) or local files (fallback)."""
        # Check Atlas availability
        self._atlas_available = self.atlas.health_check()
        
        if self._atlas_available:
            logger.info("Atlas Memory service available, loading from Atlas")
            self._load_from_atlas()
        else:
            logger.warning("Atlas Memory unavailable, falling back to local files")
            self._load_from_local()
        
        # Capture frozen snapshot
        self._system_prompt_snapshot = {
            "memory": self._render_block("memory", self._memory_entries),
            "user": self._render_block("user", self._user_entries),
        }
    
    def _load_from_atlas(self):
        """Load memories from Atlas service."""
        # Load memory entries
        memory_results = self.atlas.list_memories(limit=200, labels=[self.MEMORY_LABEL])
        self._memory_entries = [m["content"] for m in memory_results if m.get("content")]
        
        # Load user entries
        user_results = self.atlas.list_memories(limit=200, labels=[self.USER_LABEL])
        self._user_entries = [m["content"] for m in user_results if m.get("content")]
        
        logger.info(f"Loaded {len(self._memory_entries)} memory + {len(self._user_entries)} user entries from Atlas")
    
    def _load_from_local(self):
        """Load memories from local files (fallback)."""
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        self._memory_entries = self._read_file(MEMORY_DIR / "MEMORY.md")
        self._user_entries = self._read_file(MEMORY_DIR / "USER.md")
    
    def save_to_disk(self, target: str):
        """Persist to Atlas and optionally sync to local files."""
        if self._atlas_available:
            # Atlas stores are immediate via add/replace/remove
            pass
        
        if self.sync_to_local:
            self._save_to_local(target)
    
    def _save_to_local(self, target: str):
        """Save to local files for backup."""
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        if target == "memory":
            self._write_file(MEMORY_DIR / "MEMORY.md", self._memory_entries)
        elif target == "user":
            self._write_file(MEMORY_DIR / "USER.md", self._user_entries)
    
    def _entries_for(self, target: str) -> List[str]:
        return self._user_entries if target == "user" else self._memory_entries
    
    def _set_entries(self, target: str, entries: List[str]):
        if target == "user":
            self._user_entries = entries
        else:
            self._memory_entries = entries
    
    def _char_count(self, target: str) -> int:
        entries = self._entries_for(target)
        return len(ENTRY_DELIMITER.join(entries)) if entries else 0
    
    def _char_limit(self, target: str) -> int:
        return self.user_char_limit if target == "user" else self.memory_char_limit
    
    def _label_for(self, target: str) -> str:
        return self.USER_LABEL if target == "user" else self.MEMORY_LABEL
    
    def add(self, target: str, content: str) -> Dict[str, Any]:
        """Add a new memory entry."""
        content = content.strip()
        if not content:
            return {"success": False, "error": "Content cannot be empty."}
        
        entries = self._entries_for(target)
        limit = self._char_limit(target)
        
        # Reject duplicates
        if content in entries:
            return self._success_response(target, "Entry already exists (no duplicate added).")
        
        # Check size limit
        new_entries = entries + [content]
        new_total = len(ENTRY_DELIMITER.join(new_entries))
        
        if new_total > limit:
            current = self._char_count(target)
            return {
                "success": False,
                "error": f"Memory at {current:,}/{limit:,} chars. Adding would exceed limit.",
                "current_entries": entries,
                "usage": f"{current:,}/{limit:,}",
            }
        
        # Store in Atlas if available
        if self._atlas_available:
            title = content[:80] + ("..." if len(content) > 80 else "")
            self.atlas.store(content, title=title, labels=[self._label_for(target)])
        
        # Update local state
        entries.append(content)
        self._set_entries(target, entries)
        self.save_to_disk(target)
        
        return self._success_response(target, "Entry added.")
    
    def replace(self, target: str, old_text: str, new_content: str) -> Dict[str, Any]:
        """Replace an entry matching old_text with new_content."""
        old_text = old_text.strip()
        new_content = new_content.strip()
        
        if not old_text:
            return {"success": False, "error": "old_text cannot be empty."}
        if not new_content:
            return {"success": False, "error": "new_content cannot be empty. Use 'remove' to delete."}
        
        entries = self._entries_for(target)
        matches = [(i, e) for i, e in enumerate(entries) if old_text in e]
        
        if len(matches) == 0:
            return {"success": False, "error": f"No entry matched \'{old_text}\'."}
        
        if len(matches) > 1:
            unique_texts = set(e for _, e in matches)
            if len(unique_texts) > 1:
                previews = [e[:80] + ("..." if len(e) > 80 else "") for _, e in matches]
                return {
                    "success": False,
                    "error": f"Multiple entries matched \'{old_text}\'. Be more specific.",
                    "matches": previews,
                }
        
        idx = matches[0][0]
        limit = self._char_limit(target)
        
        # Check size
        test_entries = entries.copy()
        test_entries[idx] = new_content
        new_total = len(ENTRY_DELIMITER.join(test_entries))
        
        if new_total > limit:
            return {
                "success": False,
                "error": f"Replacement would put memory at {new_total:,}/{limit:,} chars.",
            }
        
        # Update local state
        entries[idx] = new_content
        self._set_entries(target, entries)
        self.save_to_disk(target)
        
        # Note: Atlas doesn't have in-place update, so we rely on local sync
        # In future, we could delete+add to Atlas
        
        return self._success_response(target, "Entry replaced.")
    
    def remove(self, target: str, old_text: str) -> Dict[str, Any]:
        """Remove an entry matching old_text."""
        old_text = old_text.strip()
        if not old_text:
            return {"success": False, "error": "old_text cannot be empty."}
        
        entries = self._entries_for(target)
        matches = [(i, e) for i, e in enumerate(entries) if old_text in e]
        
        if len(matches) == 0:
            return {"success": False, "error": f"No entry matched \'{old_text}\'."}
        
        if len(matches) > 1:
            unique_texts = set(e for _, e in matches)
            if len(unique_texts) > 1:
                previews = [e[:80] + ("..." if len(e) > 80 else "") for _, e in matches]
                return {
                    "success": False,
                    "error": f"Multiple entries matched \'{old_text}\'. Be more specific.",
                    "matches": previews,
                }
        
        idx = matches[0][0]
        entries.pop(idx)
        self._set_entries(target, entries)
        self.save_to_disk(target)
        
        return self._success_response(target, "Entry removed.")
    
    def search(self, query: str, top_k: int = 10, target: str = None) -> Dict[str, Any]:
        """
        Search memories semantically using Atlas.
        
        This is the key advantage of Atlas Memory - semantic search
        across all stored memories.
        """
        if not self._atlas_available:
            return {
                "success": False,
                "error": "Atlas Memory service not available. Semantic search requires Atlas.",
                "results": [],
            }
        
        labels = None
        if target:
            labels = [self._label_for(target)]
        
        results = self.atlas.search(query, top_k=top_k, labels=labels)
        
        return {
            "success": True,
            "query": query,
            "results": [
                {
                    "id": r.get("id"),
                    "title": r.get("title", ""),
                    "content": r.get("content", ""),
                    "score": r.get("score", 0),
                    "labels": r.get("labels", []),
                }
                for r in results
            ],
            "count": len(results),
        }
    
    def format_for_system_prompt(self, target: str) -> Optional[str]:
        """Return frozen snapshot for system prompt injection."""
        block = self._system_prompt_snapshot.get(target, "")
        return block if block else None
    
    def _success_response(self, target: str, message: str = None) -> Dict[str, Any]:
        entries = self._entries_for(target)
        current = self._char_count(target)
        limit = self._char_limit(target)
        pct = int((current / limit) * 100) if limit > 0 else 0
        
        resp = {
            "success": True,
            "target": target,
            "entries": entries,
            "usage": f"{pct}% — {current:,}/{limit:,} chars",
            "entry_count": len(entries),
            "backend": "atlas" if self._atlas_available else "local",
        }
        if message:
            resp["message"] = message
        return resp
    
    def _render_block(self, target: str, entries: List[str]) -> str:
        """Render a system prompt block."""
        if not entries:
            return ""
        
        limit = self._char_limit(target)
        content = ENTRY_DELIMITER.join(entries)
        current = len(content)
        pct = int((current / limit) * 100) if limit > 0 else 0
        
        if target == "user":
            header = f"USER PROFILE (who the user is) [{pct}% — {current:,}/{limit:,} chars]"
        else:
            header = f"MEMORY (your personal notes) [{pct}% — {current:,}/{limit:,} chars]"
        
        separator = "═" * 46
        backend = " (Atlas)" if self._atlas_available else ""
        return f"{separator}\n{header}{backend}\n{separator}\n{content}"
    
    @staticmethod
    def _read_file(path: Path) -> List[str]:
        if not path.exists():
            return []
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, IOError):
            return []
        
        if not raw.strip():
            return []
        
        entries = [e.strip() for e in raw.split("§")]
        return [e for e in entries if e]
    
    @staticmethod
    def _write_file(path: Path, entries: List[str]):
        import tempfile
        content = ENTRY_DELIMITER.join(entries) if entries else ""
        try:
            fd, tmp_path = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp", prefix=".mem_")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(content)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp_path, str(path))
            except BaseException:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise
        except (OSError, IOError) as e:
            raise RuntimeError(f"Failed to write memory file {path}: {e}")


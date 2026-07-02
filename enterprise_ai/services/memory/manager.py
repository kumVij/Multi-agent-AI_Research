import redis
import json
from typing import Any, Optional, List, Dict
from config.settings import settings
import logging

logger = logging.getLogger("enterprise_ai.services.memory")

class MemoryManager:
    def __init__(self):
        try:
            self.redis = redis.from_url(
                settings.redis_url,
                decode_responses=True
            )
            self.redis.ping()
            self._use_redis = True
            logger.info("Redis connected")
        except Exception as e:
            logger.warning("Redis unavailable, using in-memory: %s", e)
            self._use_redis = False
            self._store = {}

    def save(self, session_id: str, key: str, value: Any, ttl: int = 3600):
        full_key = f"{session_id}:{key}"
        serialized = json.dumps(value)
        if self._use_redis:
            self.redis.setex(full_key, ttl, serialized)
        else:
            self._store[full_key] = serialized

    def get(self, session_id: str, key: str) -> Optional[Any]:
        full_key = f"{session_id}:{key}"
        if self._use_redis:
            value = self.redis.get(full_key)
        else:
            value = self._store.get(full_key)
        return json.loads(value) if value else None

    def save_conversation(self, session_id: str, role: str, content: str):
        history = self.get_conversation(session_id)
        history.append({"role": role, "content": content})
        self.save(session_id, "conversation", history)

    def get_conversation(self, session_id: str) -> List[Dict]:
        return self.get(session_id, "conversation") or []

memory_manager = MemoryManager()
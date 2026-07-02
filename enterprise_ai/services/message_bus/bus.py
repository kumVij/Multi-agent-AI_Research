import asyncio
from typing import Dict, List, Callable
from dataclasses import dataclass
from datetime import datetime

@dataclass
class AgentMessage:
    sender: str
    receiver: str
    content: str
    message_type: str
    timestamp: str = None

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()

class MessageBus:
    """Allows agents to send messages directly to each other."""

    def __init__(self):
        self._queues: Dict[str, asyncio.Queue] = {}
        self._history: List[AgentMessage] = []

    def register_agent(self, agent_name: str):
        self._queues[agent_name] = asyncio.Queue()

    async def send(self, message: AgentMessage):
        self._history.append(message)
        if message.receiver in self._queues:
            await self._queues[message.receiver].put(message)

    async def receive(self, agent_name: str, timeout: float = 5.0):
        try:
            return await asyncio.wait_for(
                self._queues[agent_name].get(),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            return None

    def get_history(self, session_id: str = None) -> List[AgentMessage]:
        return self._history

message_bus = MessageBus()

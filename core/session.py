from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class SessionState:
    participant_name: str
    position: str
    target_grade: str
    experience: str

    history: List[Dict[str, str]] = field(default_factory=list)
    difficulty: int = 2
    covered_topics: List[str] = field(default_factory=list)

    def add_turn(self, role: str, content: str) -> None:
        self.history.append({"role": role, "content": content})

    def recent_history_text(self, n: int = 10) -> str:
        h = self.history[-n:]
        lines = []
        for item in h:
            role = item.get("role", "unknown").upper()
            content = item.get("content", "")
            lines.append(f"{role}: {content}")
        return "\n".join(lines)

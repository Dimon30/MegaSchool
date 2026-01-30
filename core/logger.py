import json
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any


@dataclass
class TurnLog:
    turn_id: int
    agent_visible_message: str
    user_message: str
    internal_thoughts: str


@dataclass
class InterviewLog:
    participant_name: str
    position: str
    grade: str
    experience: str
    vacancy_text: str
    roadmap: List[Dict[str, Any]]
    turns: List[TurnLog]
    final_feedback: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class JSONLogger:
    def __init__(self, path: str):
        self.path = path

    def save(self, log: InterviewLog) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(log.to_dict(), f, ensure_ascii=False, indent=2)

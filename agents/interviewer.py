from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from core.llm import get_llm


@dataclass
class InterviewerTurn:
    visible_message: str
    internal_note: str
    chosen_topic: str


class Interviewer:
    def __init__(self):
        self.llm = get_llm(temperature=0.3)
        self.parser = StrOutputParser()
        self.prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Ты — Interviewer на техническом интервью.\n"
             "Одно сообщение = короткий ответ (если нужно) + один вопрос максимум.\n"
             "Следуй roadmap и не повторяйся.\n"
             "Если intent=answer_candidate_question — ответь кандидату 2-4 предложениями и вернись к теме."),
            ("human",
             "Роль/грейд: {position} / {grade}\n"
             "Опыт: {experience}\n"
             "Roadmap (brief): {roadmap_brief}\n"
             "Covered topics: {covered_topics}\n"
             "Difficulty: {difficulty}\n\n"
             "History:\n{history}\n\n"
             "Observer steering:\n"
             "signal={signal}\nintent={intent}\nfocus={focus}\ngaps={gaps}\nnotes={notes}\n\n"
             "Сформулируй следующий шаг и в конце добавь: [TOPIC: <topic_key>].")
        ])

    def next_step(self, *, position: str, grade: str, experience: str,
                  roadmap: List[Dict[str, Any]], covered_topics: List[str],
                  difficulty: int, history: str, signal: str, intent: str,
                  focus: List[str], gaps: List[Dict[str, str]], notes: str) -> InterviewerTurn:
        brief = [{"topic": r.get("topic"), "difficulty": r.get("difficulty"), "subtopics": r.get("subtopics", [])[:4]} for r in roadmap][:10]
        chain = self.prompt | self.llm | self.parser
        raw = chain.invoke({
            "position": position,
            "grade": grade,
            "experience": experience,
            "roadmap_brief": brief,
            "covered_topics": covered_topics,
            "difficulty": difficulty,
            "history": history,
            "signal": signal,
            "intent": intent,
            "focus": focus,
            "gaps": gaps,
            "notes": notes
        }).strip()

        chosen_topic = "general"
        msg = raw
        if "[TOPIC:" in raw:
            msg, tail = raw.rsplit("[TOPIC:", 1)
            msg = msg.strip()
            chosen_topic = tail.strip().rstrip("]").strip() or "general"

        if not msg:
            msg = "Ок, продолжим. Расскажи, какие метрики ты выбираешь для оценки модели и почему?"
        return InterviewerTurn(visible_message=msg, internal_note="Generated via Ollama.", chosen_topic=chosen_topic)

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from core.llm import get_llm


@dataclass
class ObserverResult:
    signal: str
    difficulty_action: str
    focus: List[str]
    gaps: List[Dict[str, str]]
    next_intent: str
    notes: str


class Observer:
    """Hidden agent: evaluates answer and steers Interviewer. No direct questions."""

    def __init__(self):
        self.llm = get_llm(temperature=0.0)
        self.parser = JsonOutputParser()
        self.prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Ты — скрытый агент Observer на техинтервью.\n"
             "Ты НЕ пишешь кандидату.\n"
             "Верни JSON строго с полями:\n"
             "{\n"
             "  \"signal\": one of [\"good_answer\",\"uncertain\",\"confident_wrong\",\"off_topic\",\"hallucination\"],\n"
             "  \"difficulty_action\": \"raise\"|\"lower\"|\"keep\",\n"
             "  \"focus\": [string,...],\n"
             "  \"gaps\": [{\"issue\": string, \"correct\": string}, ...],\n"
             "  \"next_intent\": \"clarify\"|\"deepen\"|\"switch_topic\"|\"answer_candidate_question\",\n"
             "  \"notes\": string\n"
             "}\n"
             "НЕ предлагай готовый вопрос.\n"
             "Если кандидат спрашивает про задачи/процессы — next_intent=answer_candidate_question."),
            ("human",
             "Роль/грейд: {position} / {grade}\n"
             "Roadmap topics: {roadmap_topics}\n"
             "Текущая сложность: {difficulty}\n"
             "История:\n{history}\n\n"
             "Вопрос интервьюера:\n{question}\n\n"
             "Ответ кандидата:\n{answer}\n")
        ])

    def analyze(self, *, position: str, grade: str, roadmap_topics: List[str], difficulty: int,
                history: str, question: str, answer: str) -> ObserverResult:
        chain = self.prompt | self.llm | self.parser
        data = chain.invoke({
            "position": position,
            "grade": grade,
            "roadmap_topics": roadmap_topics,
            "difficulty": difficulty,
            "history": history,
            "question": question,
            "answer": answer
        })
        return ObserverResult(
            signal=data.get("signal", "uncertain"),
            difficulty_action=data.get("difficulty_action", "keep"),
            focus=list(data.get("focus", [])) if isinstance(data.get("focus", []), list) else [],
            gaps=list(data.get("gaps", [])) if isinstance(data.get("gaps", []), list) else [],
            next_intent=data.get("next_intent", "clarify"),
            notes=str(data.get("notes", ""))[:600],
        )

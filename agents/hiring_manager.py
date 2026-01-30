from __future__ import annotations

from typing import Any, Dict, List
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from core.llm import get_llm


class HiringManager:
    def __init__(self):
        self.llm = get_llm(temperature=0.1)
        self.parser = JsonOutputParser()
        self.prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Ты — HiringManager. Сгенерируй полезный структурированный отчёт по интервью.\n"
             "Верни JSON строго по структуре:\n"
             "{\n"
             "  \"Decision\": {\"Grade\": \"Junior\"|\"Middle\"|\"Senior\", \"Hiring Recommendation\": \"Hire\"|\"No Hire\"|\"Strong Hire\", \"Confidence Score\": 0-100},\n"
             "  \"Hard Skills\": {\"Confirmed Skills\": [string,...], \"Knowledge Gaps\": [{\"topic\": string, \"issue\": string, \"correct_answer\": string}, ...]},\n"
             "  \"Soft Skills\": {\"Clarity\": string, \"Honesty\": string, \"Engagement\": string},\n"
             "  \"Roadmap\": [string, ...]\n"
             "}\n"
             "Если кандидат ошибся — дай правильный ответ в correct_answer.\n"
             "Учитывай роль/грейд и roadmap тем."),
            ("human",
             "Role/Grade: {position} / {grade}\n"
             "Experience: {experience}\n"
             "Roadmap: {roadmap}\n\n"
             "Turns:\n{turns_text}\n\n"
             "Observer internal notes:\n{observer_summary}\n")
        ])

    def generate(self, *, position: str, grade: str, experience: str,
                 roadmap: List[Dict[str, Any]], turns_text: str, observer_summary: str) -> Dict[str, Any]:
        chain = self.prompt | self.llm | self.parser
        return chain.invoke({
            "position": position,
            "grade": grade,
            "experience": experience,
            "roadmap": roadmap,
            "turns_text": turns_text,
            "observer_summary": observer_summary
        })

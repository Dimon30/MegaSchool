from __future__ import annotations

from typing import Any, Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from core.llm import get_llm


class JobProfiler:
    """Builds a role-specific roadmap for the interview."""

    def __init__(self):
        self.llm = get_llm(temperature=0.1)
        self.parser = JsonOutputParser()
        self.prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Ты профилируешь вакансию/роль и строишь roadmap интервью.\n"
             "Верни JSON строго такого вида:\n"
             "{\n"
             "  \"profile\": {\n"
             "    \"role\": string,\n"
             "    \"grade\": string,\n"
             "    \"key_stack\": [string, ...],\n"
             "    \"core_responsibilities\": [string, ...]\n"
             "  },\n"
             "  \"roadmap\": [\n"
             "    {\"topic\": string, \"subtopics\": [string,...], \"difficulty\": 1|2|3, \"why\": string},\n"
             "    ...\n"
             "  ],\n"
             "  \"question_style\": \"concise\"|\"deep\"\n"
             "}\n"
             "Если текст вакансии пустой — ориентируйся на роль/грейд/опыт.\n"
             "Для ML-инженера включи темы: data leakage, overfitting, evaluation, feature engineering,\n"
             "serving, MLOps, TensorFlow/PyTorch basics, SQL/ETL.\n"
             "Roadmap должен быть практичным и соответствовать грейду."),
            ("human",
             "Роль: {position}\n"
             "Грейд: {grade}\n"
             "Опыт: {experience}\n"
             "Текст вакансии (может быть пустым):\n{vacancy_text}\n")
        ])

    def build(self, position: str, grade: str, experience: str, vacancy_text: str = "") -> Dict[str, Any]:
        chain = self.prompt | self.llm | self.parser
        return chain.invoke({
            "position": position,
            "grade": grade,
            "experience": experience,
            "vacancy_text": vacancy_text or ""
        })

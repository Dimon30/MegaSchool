# Multi-Agent Interview Coach v2 (Ollama + LangChain)

Полная переработка логики под **Ollama** и нормальный agentic workflow.

## Основные идеи
- **JobProfiler (LLM)** строит roadmap тем под роль/вакансию.
- **Observer (LLM)** делает скрытую рефлексию и возвращает **управляющую структуру** (intent/focus/gaps), НЕ вопросы.
- **Interviewer (LLM)** формулирует следующий шаг по roadmap, учитывая Observer.
- **HiringManager (LLM)** формирует финальный структурированный отчёт по ТЗ.
- Всё логируется в `interview_log.json`.

## Установка
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Ollama
Проверь, что Ollama работает:
```powershell
ollama list
curl http://127.0.0.1:11434/api/tags
```

Если моделей нет — скачай:
```powershell
ollama pull llama3.1:8b
```

## Запуск
```bash
python main.py
```

Команды:
- `стоп интервью` / `stop interview` — завершить и получить отчёт
- `exit` — выйти

## Настройка модели
Опционально через `.env`:
```env
OLLAMA_MODEL=llama3.1:8b
OLLAMA_BASE_URL=http://127.0.0.1:11434
```

## Структура
```
multi_agent_interview_coach_v2/
├── agents/
│   ├── job_profiler.py
│   ├── interviewer.py
│   ├── observer.py
│   └── hiring_manager.py
├── core/
│   ├── llm.py
│   ├── session.py
│   └── logger.py
├── main.py
├── requirements.txt
└── README.md
```

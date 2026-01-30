import sys
from dotenv import load_dotenv

from core.session import SessionState
from core.logger import JSONLogger, InterviewLog, TurnLog

from agents.job_profiler import JobProfiler
from agents.interviewer import Interviewer
from agents.observer import Observer
from agents.hiring_manager import HiringManager


def build_turns_text(turns):
    return "\n".join([f"Q: {t.agent_visible_message}\nA: {t.user_message}\n" for t in turns]).strip()


def build_observer_summary(turns):
    return "\n".join([f"Turn {t.turn_id}: {t.internal_thoughts}" for t in turns])[-8000:]


def print_ollama_help():
    print("\n[INFO] Для работы нужен локальный Ollama API.")
    print("Проверь:")
    print("  1) ollama list")
    print("  2) если пусто — скачай модель: ollama pull llama3.1:8b")
    print("  3) проверь API: curl http://127.0.0.1:11434/api/tags\n")


def main():
    load_dotenv()

    print("=== Multi-Agent Interview Coach (Ollama + LangChain) v2 ===")
    print("Команды: 'стоп интервью' / 'stop interview' — завершить и получить фидбэк. 'exit' — выйти.\n")

    participant_name = input("Имя кандидата: ").strip() or "Candidate"
    position = input("Позиция (например ML-инженер): ").strip() or "ML Engineer"
    target_grade = input("Целевой грейд (Junior/Middle/Senior): ").strip() or "Middle"
    experience = input("Опыт (кратко): ").strip() or "—"
    # vacancy_text = input("Текст вакансии (можно пусто): ").strip()
    

    state = SessionState(
        participant_name=participant_name,
        position=position,
        target_grade=target_grade,
        experience=experience,
        difficulty=2 if target_grade.lower().startswith("mid") else (3 if target_grade.lower().startswith("sen") else 1),
    )

    turns = []
    logger = JSONLogger("interview_log.json")

    profiler = JobProfiler()
    interviewer = Interviewer()
    observer = Observer()
    hiring_manager = HiringManager()

    try:
        profile_data = profiler.build(position, target_grade, experience, vacancy_text)
    except Exception as e:
        print("\n[ERROR] Не удалось построить roadmap через Ollama.")
        print_ollama_help()
        print(f"Детали: {type(e).__name__}: {e}")
        return

    roadmap = profile_data.get("roadmap", []) or []
    roadmap_topics = [r.get("topic", "general") for r in roadmap if isinstance(r, dict)]
    if not roadmap_topics:
        roadmap_topics = ["ml_basics", "evaluation", "training", "serving"]

    # First step: start on the first roadmap topic
    state.add_turn("meta", f"profile: role={position}, grade={target_grade}, exp={experience}")

    try:
        first = interviewer.next_step(
            position=position,
            grade=target_grade,
            experience=experience,
            roadmap=roadmap,
            covered_topics=state.covered_topics,
            difficulty=state.difficulty,
            history=state.recent_history_text(),
            signal="good_answer",
            intent="clarify",
            focus=[roadmap_topics[0]],
            gaps=[],
            notes="Start interview based on roadmap."
        )
    except Exception as e:
        print("\n[ERROR] Не удалось сгенерировать первый вопрос через Ollama.")
        print_ollama_help()
        print(f"Детали: {type(e).__name__}: {e}")
        return

    current_question = first.visible_message
    if first.chosen_topic and first.chosen_topic not in state.covered_topics:
        state.covered_topics.append(first.chosen_topic)

    print(f"\nInterviewer: {current_question}")
    state.add_turn("interviewer", current_question)

    turn_id = 1
    while True:
        user_msg = input("\nYou: ").strip()
        if not user_msg:
            continue

        if user_msg.lower() in {"exit", "quit"}:
            print("Выход.")
            return

        if user_msg.lower() in {"стоп интервью", "stop interview", "stop", "стоп"}:
            turns_text = build_turns_text(turns)
            obs_summary = build_observer_summary(turns)

            try:
                feedback = hiring_manager.generate(
                    position=position,
                    grade=target_grade,
                    experience=experience,
                    roadmap=roadmap,
                    turns_text=turns_text,
                    observer_summary=obs_summary
                )
            except Exception as e:
                feedback = {
                    "Decision": {"Grade": target_grade, "Hiring Recommendation": "No Hire", "Confidence Score": 50},
                    "Hard Skills": {"Confirmed Skills": [], "Knowledge Gaps": [{"topic": "ollama_error", "issue": "Не удалось сгенерировать отчёт", "correct_answer": str(e)}]},
                    "Soft Skills": {"Clarity": "—", "Honesty": "—", "Engagement": "—"},
                    "Roadmap": []
                }

            log_obj = InterviewLog(
                participant_name=participant_name,
                position=position,
                grade=target_grade,
                experience=experience,
                vacancy_text=vacancy_text,
                roadmap=roadmap,
                turns=turns,
                final_feedback=feedback
            )
            logger.save(log_obj)

            print("\n=== FINAL FEEDBACK ===")
            print(feedback)
            print("\nЛог сохранён в interview_log.json")
            return

        state.add_turn("candidate", user_msg)

        try:
            obs = observer.analyze(
                position=position,
                grade=target_grade,
                roadmap_topics=roadmap_topics,
                difficulty=state.difficulty,
                history=state.recent_history_text(),
                question=current_question,
                answer=user_msg
            )
        except Exception as e:
            print("\n[ERROR] Не удалось проанализировать ответ (Observer).")
            print_ollama_help()
            print(f"Детали: {type(e).__name__}: {e}")
            return

        if obs.difficulty_action == "raise":
            state.difficulty = min(3, state.difficulty + 1)
        elif obs.difficulty_action == "lower":
            state.difficulty = max(1, state.difficulty - 1)

        try:
            nxt = interviewer.next_step(
                position=position,
                grade=target_grade,
                experience=experience,
                roadmap=roadmap,
                covered_topics=state.covered_topics,
                difficulty=state.difficulty,
                history=state.recent_history_text(),
                signal=obs.signal,
                intent=obs.next_intent,
                focus=obs.focus,
                gaps=obs.gaps,
                notes=obs.notes
            )
        except Exception as e:
            print("\n[ERROR] Не удалось сгенерировать следующий вопрос (Interviewer).")
            print_ollama_help()
            print(f"Детали: {type(e).__name__}: {e}")
            return

        internal = f"[Observer]: signal={obs.signal}; intent={obs.next_intent}; focus={obs.focus}; gaps={obs.gaps}; notes={obs.notes}\n" \
                   f"[Interviewer]: chosen_topic={nxt.chosen_topic}; difficulty={state.difficulty}"
        turns.append(TurnLog(
            turn_id=turn_id,
            agent_visible_message=current_question,
            user_message=user_msg,
            internal_thoughts=internal
        ))

        log_obj = InterviewLog(
            participant_name=participant_name,
            position=position,
            grade=target_grade,
            experience=experience,
            vacancy_text=vacancy_text,
            roadmap=roadmap,
            turns=turns,
            final_feedback=None
        )
        logger.save(log_obj)

        current_question = nxt.visible_message
        if nxt.chosen_topic and nxt.chosen_topic not in state.covered_topics:
            state.covered_topics.append(nxt.chosen_topic)

        state.add_turn("interviewer", current_question)
        print(f"\nInterviewer: {current_question}")
        turn_id += 1


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(0)

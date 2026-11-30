import os
from datetime import datetime

import streamlit as st
from openai import OpenAI

st.set_page_config(
    page_title="AI Конспект",
    page_icon="📚",
    layout="wide",
)

DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
DEFAULT_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")


def build_prompt(material: str, length: str, include_terms: bool, include_questions: bool) -> str:
    extras = []
    if include_terms:
        extras.append("## Словник ключових термінів\n(Випиши 5–8 головних термінів із тексту та коротко поясни їх)")
    if include_questions:
        extras.append("## Запитання для самоперевірки\n(Створи 5 запитань за текстом із короткими відповідями)")

    extra_text = "\n\n".join(extras)

    return f"""
Твоє завдання — переробити довгий навчальний текст у стислий, структурований конспект українською мовою.
ЗАБОРОНЕНО просто копіювати речення або переписувати весь текст підряд. Ти маєш узагальнити інформацію, прибрати другорядні деталі та залишити лише суть.

Обов'язкова структура відповіді:
## Тема та мета
(1–2 речення про що цей матеріал)

## Основні тези
(Стислий виклад головних ідей у вигляді маркованих списків та підзаголовків. Орієнтовний обсяг: {length})

{extra_text}

## Висновок
(Короткий підсумок у 2–3 реченнях)

Правила:
- Використовуй лише факти з наданого тексту, нічого не вигадуй.
- Пиши одразу конспект, без вступних слів.

Текст для опрацювання:
\"\"\"
{material}
\"\"\"
""".strip()


def generate_summary(material: str, length: str, include_terms: bool, include_questions: bool,
                     model: str, base_url: str) -> str:
    client = OpenAI(base_url=base_url, api_key="ollama", timeout=180.0)
    prompt = build_prompt(material, length, include_terms, include_questions)

    token_limits = {
        "Короткий (основні тези)": 600,
        "Середній (основні тези та пояснення)": 1200,
        "Детальний (розгорнутий конспект)": 2000,
    }
    max_out_tokens = token_limits.get(length, 1200)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "Ти експерт зі створення стислих навчальних конспектів українською мовою. Ти завжди скорочуєш і структуруєш текст, ніколи не копіюєш його повністю.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        max_tokens=max_out_tokens,
        extra_body={
            "options": {
                "num_ctx": 8192,         
                "repeat_penalty": 1.15,  
            }
        },
    )
    result = response.choices[0].message.content
    if not result or not result.strip():
        raise ValueError("Модель повернула порожню відповідь.")
    return result.strip()


st.title("📚 AI-конспект")
st.write("Автоматичне створення структурованих конспектів із навчальних матеріалів за допомогою локальної AI-моделі.")

with st.sidebar:
    st.header("Налаштування AI")
    model = st.text_input("Модель Ollama", value=DEFAULT_MODEL)
    base_url = st.text_input("Адреса API", value=DEFAULT_BASE_URL)
    st.caption("Стандартна адреса Ollama: http://localhost:11434/v1")
    st.divider()
    st.caption("Результат AI потрібно перевіряти за початковим матеріалом.")

material = st.text_area(
    "Вставте навчальний матеріал",
    height=320,
    placeholder="Вставте текст лекції, навчальної статті або конспекту...",
)

left, right = st.columns(2)
with left:
    length = st.selectbox(
        "Бажана довжина конспекту",
        ["Короткий (основні тези)", "Середній (основні тези та пояснення)", "Детальний (розгорнутий конспект)"],
        index=1,
    )
with right:
    st.write("Додаткові розділи")
    include_terms = st.checkbox("Словник ключових термінів", value=True)
    include_questions = st.checkbox("Запитання для самоперевірки", value=True)

if st.button("Створити конспект", type="primary", use_container_width=True):
    if len(material.strip()) < 100:
        st.warning("Додайте більше тексту: бажано щонайменше 100 символів.")
    elif not model.strip():
        st.error("Вкажіть назву встановленої моделі Ollama.")
    else:
        try:
            with st.spinner("AI аналізує матеріал і створює конспект..."):
                summary = generate_summary(
                    material.strip(),
                    length,
                    include_terms,
                    include_questions,
                    model.strip(),
                    base_url.strip(),
                )
            st.session_state["summary"] = summary
            st.session_state["source_material"] = material.strip()
            st.session_state["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            st.success("Конспект створено. Перевірте його точність за оригіналом.")
        except Exception as exc:
            st.error(
                "Не вдалося створити конспект. Переконайтеся, що Ollama запущена, "
                "модель встановлена, а адреса API вказана правильно."
            )
            with st.expander("Технічні подробиці"):
                st.code(str(exc))

if st.session_state.get("summary"):
    st.divider()
    st.subheader("Готовий конспект")
    st.caption(f"Створено: {st.session_state.get('generated_at', '')}")
    st.markdown(st.session_state["summary"])

    download_content = st.session_state["summary"]
    st.download_button(
        "Завантажити конспект (.md)",
        data=download_content,
        file_name="navchalnyi_konspekt.md",
        mime="text/markdown",
        use_container_width=True,
    )

    with st.expander("Показати початковий матеріал"):
        st.text(st.session_state.get("source_material", ""))

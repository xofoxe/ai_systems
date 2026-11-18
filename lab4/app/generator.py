import json
from openai import OpenAI, APIConnectionError, APITimeoutError

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    timeout=120.0
)

def generate_test(topic, count, difficulty):
    prompt = f"""
    Створи тест на тему: {topic}.
    Кількість запитань: {count}.
    Складність: {difficulty}.

    Для кожного запитання створи 4 варіанти відповіді.
    Вкажи правильний варіант та коротке пояснення.

    Поверни результат тільки у форматі JSON:
    {{
      "questions": [
        {{
          "question": "Текст запитання",
          "options": ["A", "B", "C", "D"],
          "correct": 0,
          "explanation": "Пояснення"
        }}
      ]
    }}
    """

    try:
        response = client.chat.completions.create(
            model="llama3.1:8b",
            messages=[
                {
                    "role": "system",
                    "content": "Ти генератор навчальних тестів. Повертаєш лише коректний JSON."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.4,
            max_tokens=1800,
            extra_body={
                "options": {
                    "num_ctx": 4096
                }
            }
        )

        content = response.choices[0].message.content
        data = json.loads(content)

        if not isinstance(data.get("questions"), list):
            raise ValueError("Відповідь не містить списку запитань.")

        return data

    except APIConnectionError:
        raise RuntimeError(
            "Не вдалося підключитися до Ollama. "
            "Перевірте, чи запущений локальний сервер."
        )

    except APITimeoutError:
        raise RuntimeError(
            "Час очікування відповіді вичерпано. "
            "Спробуйте зменшити кількість запитань."
        )

    except json.JSONDecodeError:
        raise RuntimeError(
            "Модель повернула некоректний JSON. "
            "Спробуйте повторити генерацію."
        )

    except ValueError as error:
        raise RuntimeError(str(error))
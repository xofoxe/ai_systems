import streamlit as st
from generator import generate_test

st.title("TestGen — генератор тестів")

topic = st.text_input("Тема тесту")
count = st.slider("Кількість запитань", 1, 10, 5)

difficulty = st.selectbox(
    "Складність",
    ["Легка", "Середня", "Висока"]
)

if st.button("Згенерувати тест"):
    if not topic.strip():
        st.warning("Введіть тему тесту.")
    else:
        try:
            with st.spinner("Модель генерує тест. Зачекайте..."):
                test = generate_test(topic, count, difficulty)

            st.success("Тест успішно створено!")

            for i, question in enumerate(test["questions"], 1):
                st.subheader(f"Запитання {i}")
                st.write(question["question"])

                for option in question["options"]:
                    st.write(option)

                with st.expander("Показати правильну відповідь"):
                    st.write(
                        question["options"][question["correct"]]
                    )
                    st.write(question["explanation"])

        except RuntimeError as error:
            st.error(str(error))
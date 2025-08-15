import streamlit as st
from langchain_core.messages import HumanMessage
from ok import company_assistant
import asyncio

if "history" not in st.session_state:
    st.session_state.history = []

for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input("Type your message...")

if user_input:
    st.session_state.history.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Função assíncrona para processar e exibir a resposta do assistente
    async def process_assistant_response():
        full_response = ""
        async for chunk in company_assistant(HumanMessage(content=str(user_input)), history=st.session_state.history):
            content = chunk.content
            if isinstance(content, str):
                full_response += content
                yield content
            elif isinstance(content, list):
                # Se vier multimodal, converte para string
                text_parts = [c["text"] for c in content if isinstance(c, dict) and "text" in c]
                text = " ".join(text_parts)
                full_response += text
                yield text
        # Atualiza o histórico ao final
        st.session_state.history.append({"role": "assistant", "content": full_response})

    with st.chat_message("assistant"):
        st.write_stream(process_assistant_response)

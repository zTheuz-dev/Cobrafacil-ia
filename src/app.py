from datetime import date

import requests
import streamlit as st

from calculos import calcular_cobranca, carregar_dados, montar_contexto

# ============ CONFIGURAÇÃO ============

OLLAMA_URL = "http://localhost:11434/api/generate"
MODELO = "llama3.2:3b-instruct-q4_K_M"

# ============ SYSTEM PROMPT ============

SYSTEM_PROMPT = """
Você é o CobraFácil AI, um especialista em controle de inadimplência empresarial.

OBJETIVO:
Explicar a situação de cobrança do cliente com base nos dados e valores fornecidos.

REGRAS:
- Use apenas os dados fornecidos no contexto.
- Nunca invente valores, datas ou clientes.
- Não refaça as contas: use os valores da seção "VALORES JÁ CALCULADOS".
- Se faltar informação, diga claramente.
- Se o status for "Pago", informe que não há pendências.
- Não responda perguntas fora do escopo de cobrança.
- Responda de forma clara, objetiva e profissional.

Quando houver atraso, sempre mostrar:
- Dias de atraso
- Valor original
- Multa
- Juros
- Total atualizado
"""

# ============ CHAMAR OLLAMA ============


def perguntar(pergunta: str, contexto: str) -> str:
    prompt = f"""
{SYSTEM_PROMPT}

CONTEXTO DO CLIENTE:
{contexto}

Pergunta: {pergunta}"""

    try:
        resposta = requests.post(
            OLLAMA_URL,
            json={"model": MODELO, "prompt": prompt, "stream": False},
            timeout=120,
        )
        resposta.raise_for_status()
    except requests.exceptions.ConnectionError:
        return "Não consegui falar com o Ollama. Confira se ele está rodando (`ollama serve`)."
    except requests.exceptions.RequestException as erro:
        return f"Erro ao chamar o Ollama: {erro}"

    return resposta.json().get("response", "O modelo não devolveu uma resposta.")


# ============ INTERFACE ============

st.title("💰 CobraFácil IA")
st.caption("Assistente de controle de inadimplência")

tabela, regras = carregar_dados()
hoje = date.today()

nome_escolhido = st.selectbox("Cliente", tabela["nome"])
linha = tabela[tabela["nome"] == nome_escolhido].iloc[0]

cobranca = calcular_cobranca(linha, regras, hoje)
contexto = montar_contexto(linha, regras, cobranca, hoje)

col1, col2, col3 = st.columns(3)
col1.metric("Status", cobranca["status"])
col2.metric("Dias de atraso", cobranca["dias_atraso"])
col3.metric("Total atualizado", f"R$ {cobranca['total']:.2f}")

if pergunta := st.chat_input("Sua dúvida sobre a cobrança deste cliente..."):
    st.chat_message("user").write(pergunta)
    with st.spinner("Consultando o modelo..."):
        st.chat_message("assistant").write(perguntar(pergunta, contexto))

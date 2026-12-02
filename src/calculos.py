"""Leitura dos dados e cálculo de multa e juros.

Este módulo não depende do Streamlit nem do Ollama.
Assim dá para testar os cálculos sozinhos (veja tests/test_calculos.py).
"""

import json
from datetime import date
from pathlib import Path

import pandas as pd

# Pasta data/ calculada a partir deste arquivo.
# Assim o app funciona mesmo se for executado de outra pasta.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def carregar_dados(data_dir: Path = DATA_DIR) -> tuple[pd.DataFrame, dict]:
    """Junta cliente, contrato e financeiro em uma tabela só.

    Cada linha do resultado é um contrato, já com os dados do cliente
    e o status do pagamento.
    """
    cliente = pd.read_csv(data_dir / "cliente.csv")
    contrato = pd.read_csv(data_dir / "contrato.csv")
    financeiro = pd.read_csv(data_dir / "financeiro.csv")
    with open(data_dir / "regras.json", encoding="utf-8") as arquivo:
        regras = json.load(arquivo)

    tabela = contrato.merge(cliente, on="id_cliente").merge(financeiro, on="id_contrato")
    return tabela, regras


def calcular_cobranca(linha: pd.Series, regras: dict, hoje: date) -> dict:
    """Calcula dias de atraso, multa, juros e total de um contrato.

    O cálculo é feito em Python, e não pelo modelo de IA,
    porque modelos de linguagem erram contas com facilidade.
    """
    valor = float(linha["valor_mensal"])
    vencimento = date.fromisoformat(linha["data_vencimento"])

    resultado = {
        "status": linha["status_pagamento"],
        "valor_original": valor,
        "dias_atraso": 0,
        "multa": 0.0,
        "juros": 0.0,
        "total": valor,
    }

    if linha["status_pagamento"] != "Em Aberto":
        return resultado

    dias_atraso = max((hoje - vencimento).days, 0)
    if dias_atraso == 0:
        return resultado

    multa = valor * regras["multa_percentual"] / 100
    juros = valor * regras["juros_dia_percentual"] / 100 * dias_atraso

    resultado.update(
        dias_atraso=dias_atraso,
        multa=round(multa, 2),
        juros=round(juros, 2),
        total=round(valor + multa + juros, 2),
    )
    return resultado


def montar_contexto(linha: pd.Series, regras: dict, cobranca: dict, hoje: date) -> str:
    """Monta o texto com os dados de UM cliente para enviar ao modelo."""
    data_pagamento = linha["data_pagamento"] if pd.notna(linha["data_pagamento"]) else "não informado"

    return f"""
CLIENTE:
Nome: {linha['nome']}
CNPJ: {linha['cnpj']}
Tipo de Contrato: {linha['tipo_contrato']}

DADOS DO CONTRATO:
Valor Mensal: R$ {cobranca['valor_original']:.2f}
Data de Vencimento: {linha['data_vencimento']}

SITUAÇÃO FINANCEIRA:
Status do Pagamento: {cobranca['status']}
Data de Pagamento: {data_pagamento}

REGRAS DE COBRANÇA:
Multa: {regras['multa_percentual']}%
Juros ao dia: {regras['juros_dia_percentual']}%
Data Atual: {hoje.isoformat()}

VALORES JÁ CALCULADOS (use exatamente estes números):
Dias de atraso: {cobranca['dias_atraso']}
Multa: R$ {cobranca['multa']:.2f}
Juros: R$ {cobranca['juros']:.2f}
Total atualizado: R$ {cobranca['total']:.2f}
"""

"""Testes dos cálculos de cobrança. Rode com: pytest"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from calculos import calcular_cobranca, carregar_dados, montar_contexto  # noqa: E402

REGRAS = {"multa_percentual": 2, "juros_dia_percentual": 0.03}


def linha(status, vencimento="2026-02-10", valor=2500.0):
    return {"status_pagamento": status, "data_vencimento": vencimento, "valor_mensal": valor}


def test_contrato_pago_nao_tem_multa():
    r = calcular_cobranca(linha("Pago"), REGRAS, date(2026, 3, 1))
    assert r["multa"] == 0 and r["juros"] == 0 and r["total"] == 2500.0


def test_contrato_em_aberto_com_10_dias_de_atraso():
    r = calcular_cobranca(linha("Em Aberto"), REGRAS, date(2026, 2, 20))
    assert r["dias_atraso"] == 10
    assert r["multa"] == 50.0  # 2% de 2500
    assert r["juros"] == 7.5  # 0,03% de 2500 x 10 dias
    assert r["total"] == 2557.5


def test_em_aberto_antes_do_vencimento_nao_cobra():
    r = calcular_cobranca(linha("Em Aberto"), REGRAS, date(2026, 2, 1))
    assert r["dias_atraso"] == 0 and r["total"] == 2500.0


def test_contexto_tem_so_um_cliente():
    tabela, regras = carregar_dados()
    primeira = tabela.iloc[0]
    cobranca = calcular_cobranca(primeira, regras, date(2026, 3, 1))
    contexto = montar_contexto(primeira, regras, cobranca, date(2026, 3, 1))
    nomes_no_contexto = [n for n in tabela["nome"] if n in contexto]
    assert nomes_no_contexto == [primeira["nome"]]

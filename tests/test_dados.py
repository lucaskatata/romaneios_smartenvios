"""Testes das regras de dados, com dados inventados e pequenos."""

import pandas as pd
import pytest

from romaneios.dados import (
    filtrar_por_periodo,
    limpar_romaneios,
    periodo_por_opcao,
    resumir_por_transportadora,
)


def planilha_bruta() -> pd.DataFrame:
    return pd.DataFrame(
        [
            ["R1", "Hub A", "Transportadora X", "10", "01/12/2026", "", "", ""],
            ["R2", "Hub A", "Transportadora Y", "5", "02/12", "", "obs", ""],
            ["R3", "Hub B", "Transportadora X", "7", "2026-12-03", "", "", ""],
            # Linha inválida: sem quantidade. Deve sair na limpeza.
            ["R4", "Hub B", "Transportadora X", "", "03/12/2026", "", "", ""],
            # Linha inválida: sem transportadora. Deve sair na limpeza.
            ["R5", "Hub B", "", "3", "03/12/2026", "", "", ""],
        ]
    )


def test_limpar_romaneios_remove_invalidos_e_converte_tipos():
    df = limpar_romaneios(planilha_bruta(), ano_padrao=2026)

    assert df["codigo"].tolist() == ["R1", "R2", "R3"]
    assert df["quantidade"].tolist() == [10, 5, 7]
    assert df["data"].dt.strftime("%Y-%m-%d").tolist() == [
        "2026-12-01",
        "2026-12-02",
        "2026-12-03",
    ]


def test_limpar_romaneios_reclama_de_planilha_incompleta():
    with pytest.raises(ValueError, match="menos colunas"):
        limpar_romaneios(pd.DataFrame([["R1", "Hub A"]]))


def test_ultimos_7_dias_inclui_o_dia_final_e_mais_seis():
    inicio, fim = periodo_por_opcao(
        "Últimos 7 dias",
        data_mais_recente=pd.Timestamp("2026-12-23"),
        data_mais_antiga=pd.Timestamp("2026-01-01"),
    )

    assert inicio == pd.Timestamp("2026-12-17")
    assert fim == pd.Timestamp("2026-12-23")
    assert (fim - inicio).days + 1 == 7


def test_filtrar_e_resumir_por_transportadora():
    df = limpar_romaneios(planilha_bruta(), ano_padrao=2026)
    filtrado = filtrar_por_periodo(
        df, pd.Timestamp("2026-12-02"), pd.Timestamp("2026-12-03")
    )
    resumo = resumir_por_transportadora(filtrado)

    assert filtrado["codigo"].tolist() == ["R2", "R3"]
    assert resumo.iloc[0]["transportadora"] == "Transportadora X"
    assert resumo.iloc[0]["volumes"] == 7
    assert resumo["participacao"].sum() == pytest.approx(1.0)

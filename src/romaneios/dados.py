"""Regras de dados dos romaneios.

Este módulo não conhece o Streamlit. Ele só recebe dados, limpa, filtra e
resume. Isso permite testar as regras sem abrir a interface.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

import pandas as pd

# A planilha é lida por posição porque os nomes das colunas dela podem mudar.
# Se a ordem das colunas mudar, é aqui que o ajuste deve ser feito.
COLUNAS_PLANILHA = [
    "codigo",
    "hub",
    "transportadora",
    "quantidade",
    "data",
    "drive",
    "observacao",
    "coluna_extra",
]

COLUNAS_OBRIGATORIAS = ["codigo", "transportadora", "quantidade", "data"]

_DATA_SEM_ANO = re.compile(r"^\d{1,2}/\d{1,2}$")


def _completar_ano(valor: object, ano_padrao: int) -> object:
    """Completa datas antigas no formato dd/mm com o ano informado."""
    if isinstance(valor, str):
        texto = valor.strip()
        if _DATA_SEM_ANO.match(texto):
            return f"{texto}/{ano_padrao}"
        return texto
    return valor


def converter_datas(serie: pd.Series, *, ano_padrao: int | None = None) -> pd.Series:
    """Converte datas da planilha para o tipo datetime do pandas.

    Aceita os formatos que a planilha já usou ou pode exportar:
    dd/mm, dd/mm/aaaa e aaaa-mm-dd. Valores inválidos viram NaT.
    """
    ano = ano_padrao or date.today().year
    preparada = serie.map(lambda valor: _completar_ano(valor, ano))

    # Tentamos cada formato explicitamente, em vez de deixar o pandas
    # adivinhar. Com format="mixed" e dayfirst=True, versões novas do
    # pandas podem ler "2026-12-03" como 12 de março, trocando mês e dia.
    convertida = pd.Series(pd.NaT, index=serie.index, dtype="datetime64[ns]")
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y", "%Y/%m/%d"):
        faltando = convertida.isna()
        if not faltando.any():
            break
        convertida.loc[faltando] = pd.to_datetime(
            preparada.loc[faltando], errors="coerce", format=formato
        )
    return convertida


def limpar_romaneios(bruto: pd.DataFrame, *, ano_padrao: int | None = None) -> pd.DataFrame:
    """Transforma o CSV bruto da planilha em um DataFrame confiável."""
    if bruto.shape[1] < len(COLUNAS_PLANILHA):
        raise ValueError(
            "A planilha retornou menos colunas do que o esperado. "
            "Confira se a aba e a ordem das colunas continuam as mesmas."
        )

    df = bruto.iloc[:, : len(COLUNAS_PLANILHA)].copy()
    df.columns = COLUNAS_PLANILHA
    df = df.drop(columns=["coluna_extra"])

    for coluna in ["codigo", "hub", "transportadora", "drive", "observacao"]:
        df[coluna] = df[coluna].astype("string").str.strip()

    df["data"] = converter_datas(df["data"], ano_padrao=ano_padrao)
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")

    # Só descartamos a linha quando falta algo essencial para o relatório.
    # Observação, hub e drive vazios não apagam um romaneio válido.
    df = df.dropna(subset=COLUNAS_OBRIGATORIAS)
    df = df[df["transportadora"].notna() & (df["transportadora"] != "")]
    df["quantidade"] = df["quantidade"].astype(int)

    for coluna in ["hub", "drive", "observacao"]:
        df[coluna] = df[coluna].fillna("")

    return df.sort_values("data").reset_index(drop=True)


def carregar_romaneios(url_csv: str) -> pd.DataFrame:
    """Baixa o CSV da planilha e devolve os dados já limpos."""
    bruto = pd.read_csv(url_csv, dtype="string", keep_default_na=True)
    return limpar_romaneios(bruto)


def periodo_por_opcao(
    opcao: str,
    *,
    data_mais_recente: pd.Timestamp,
    data_mais_antiga: pd.Timestamp,
) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """Traduz a opção escolhida na tela para um intervalo de datas.

    Retorna None para "Personalizado", porque nesse caso quem define o
    intervalo é a pessoa, no seletor de datas da interface.
    """
    fim = data_mais_recente.normalize()

    if opcao == "Último dia com dados":
        return fim, fim
    if opcao == "Últimos 7 dias":
        # 7 dias corridos incluindo o dia final: fim - 6, não fim - 7.
        return fim - timedelta(days=6), fim
    if opcao == "Últimos 30 dias":
        return fim - timedelta(days=29), fim
    if opcao == "Personalizado":
        return None

    raise ValueError(f"Opção de período desconhecida: {opcao!r}")


def filtrar_por_periodo(
    df: pd.DataFrame,
    data_inicio: pd.Timestamp,
    data_final: pd.Timestamp,
) -> pd.DataFrame:
    """Mantém apenas os romaneios entre as duas datas, inclusive."""
    inicio = pd.Timestamp(data_inicio).normalize()
    fim = pd.Timestamp(data_final).normalize()
    mascara = df["data"].dt.normalize().between(inicio, fim)
    return df.loc[mascara].copy()


def resumir_por_transportadora(df: pd.DataFrame) -> pd.DataFrame:
    """Resume volumes e romaneios por transportadora, do maior para o menor."""
    if df.empty:
        return pd.DataFrame(
            columns=["transportadora", "volumes", "romaneios", "participacao"]
        )

    resumo = (
        df.groupby("transportadora", as_index=False)
        .agg(volumes=("quantidade", "sum"), romaneios=("codigo", "count"))
        .sort_values("volumes", ascending=False)
        .reset_index(drop=True)
    )
    total = resumo["volumes"].sum()
    resumo["participacao"] = resumo["volumes"] / total if total else 0.0
    return resumo

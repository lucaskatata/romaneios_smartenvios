"""Interface Streamlit do relatório de romaneios.

Este arquivo cuida só da tela: ler a configuração, mostrar controles,
métricas, tabela e gráfico. As regras de dados ficam em
``src/romaneios/dados.py`` e podem ser testadas sem abrir o Streamlit.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Permite importar o pacote que vive em src/, tanto localmente quanto
# no Streamlit Community Cloud, sem precisar instalar o projeto.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from romaneios.dados import (  # noqa: E402
    carregar_romaneios,
    filtrar_por_periodo,
    periodo_por_opcao,
    resumir_por_transportadora,
)

OPCOES_PERIODO = [
    "Último dia com dados",
    "Últimos 7 dias",
    "Últimos 30 dias",
    "Personalizado",
]


def obter_url_csv() -> str | None:
    """Busca a URL da planilha fora do código.

    No Streamlit Cloud, configure o segredo ROMANEIOS_CSV_URL.
    Localmente, vale o mesmo segredo em .streamlit/secrets.toml
    ou a variável de ambiente com o mesmo nome.
    """
    try:
        url = st.secrets.get("ROMANEIOS_CSV_URL")
    except Exception:
        url = None
    return url or os.environ.get("ROMANEIOS_CSV_URL")


@st.cache_data(ttl=600, show_spinner="Carregando romaneios...")
def carregar_dados(url_csv: str) -> pd.DataFrame:
    """Carrega os dados com cache de 10 minutos.

    Sem cache, o Streamlit baixaria a planilha de novo a cada clique.
    """
    return carregar_romaneios(url_csv)


def formatar_numero(valor: int) -> str:
    """Formata inteiro no padrão brasileiro: 1234 vira 1.234."""
    return f"{valor:,}".replace(",", ".")


def escolher_periodo(df: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Mostra o seletor de período e devolve o intervalo escolhido."""
    opcao = st.selectbox("Período", OPCOES_PERIODO)
    intervalo = periodo_por_opcao(
        opcao,
        data_mais_recente=df["data"].max(),
        data_mais_antiga=df["data"].min(),
    )
    if intervalo is not None:
        return intervalo

    selecao = st.date_input(
        "Selecione o período",
        value=(df["data"].min().date(), df["data"].max().date()),
        min_value=df["data"].min().date(),
        max_value=df["data"].max().date(),
    )
    # Enquanto a pessoa ainda está escolhendo, o date_input pode
    # devolver uma data só. Nesse caso, usamos o mesmo dia no início e no fim.
    if isinstance(selecao, tuple) and len(selecao) == 2:
        inicio, fim = selecao
    elif isinstance(selecao, tuple) and len(selecao) == 1:
        inicio = fim = selecao[0]
    else:
        inicio = fim = selecao
    return pd.Timestamp(inicio), pd.Timestamp(fim)


def mostrar_resumo(df_filtrado: pd.DataFrame) -> None:
    """Mostra métricas, tabela e gráfico do período filtrado."""
    total_volumes = int(df_filtrado["quantidade"].sum())
    total_romaneios = int(df_filtrado["codigo"].count())
    resumo = resumir_por_transportadora(df_filtrado)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de volumes", formatar_numero(total_volumes))
    col2.metric("Romaneios", formatar_numero(total_romaneios))
    col3.metric("Transportadoras", formatar_numero(len(resumo)))
    media = total_volumes / total_romaneios if total_romaneios else 0
    col4.metric("Volumes por romaneio", f"{media:.1f}".replace(".", ","))

    st.subheader("Volumes por transportadora")

    tabela = resumo.rename(
        columns={
            "transportadora": "Transportadora",
            "volumes": "Volumes",
            "romaneios": "Romaneios",
            "participacao": "Participação",
        }
    )
    st.dataframe(
        tabela,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Participação": st.column_config.NumberColumn(format="percent"),
        },
    )
    st.bar_chart(resumo.set_index("transportadora")["volumes"])


def main() -> None:
    st.set_page_config(page_title="Romaneios SmartEnvios", layout="wide")
    st.title("Romaneios")

    url_csv = obter_url_csv()
    if not url_csv:
        st.error(
            "A URL da planilha não foi configurada. "
            "Defina o segredo ROMANEIOS_CSV_URL no Streamlit Cloud "
            "ou em .streamlit/secrets.toml na sua máquina."
        )
        st.stop()

    try:
        df = carregar_dados(url_csv)
    except Exception:
        st.error(
            "Não consegui carregar a planilha agora. "
            "Confira se ela continua compartilhada e se a aba não mudou."
        )
        st.stop()

    if df.empty:
        st.warning("A planilha foi carregada, mas não há romaneios válidos nela.")
        st.stop()

    data_inicio, data_final = escolher_periodo(df)
    df_filtrado = filtrar_por_periodo(df, data_inicio, data_final)

    if data_inicio == data_final:
        st.subheader(f"Dados de {data_inicio:%d/%m/%Y}")
    else:
        st.subheader(f"Dados de {data_inicio:%d/%m/%Y} até {data_final:%d/%m/%Y}")

    if df_filtrado.empty:
        st.warning("Nenhum romaneio nesse período.")
        return

    mostrar_resumo(df_filtrado)
    st.caption(
        f"Último romaneio da planilha: {df['data'].max():%d/%m/%Y}. "
        "Os dados são atualizados a cada 10 minutos."
    )


if __name__ == "__main__":
    main()

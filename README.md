# Romaneios SmartEnvios

Relatório em Streamlit dos romaneios da unidade: total de volumes,
quantidade de romaneios e volumes por transportadora, com filtro por período.
Os dados vêm de uma planilha do Google Sheets lida como CSV.

## Como o projeto está organizado

```text
main.py                  Interface Streamlit: controles, métricas e gráfico
src/romaneios/dados.py   Regras de dados: limpar, filtrar e resumir
tests/test_dados.py      Testes das regras, com dados inventados
requirements.txt         Dependências para o Streamlit Community Cloud
pyproject.toml           Dependências para rodar localmente com uv
.streamlit/secrets.toml.example
                         Modelo do segredo com a URL da planilha
```

A ideia central: **a interface não sabe limpar dados, e as regras de dados
não sabem que o Streamlit existe.** Assim, cada parte pode ser lida e
testada separadamente.

## Configuração

A URL da planilha não fica no código. Ela é um segredo chamado
`ROMANEIOS_CSV_URL`.

### Na sua máquina

1. Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml`.
2. Troque o valor de exemplo pela URL de exportação CSV da planilha.
3. Nunca suba o `secrets.toml` para o GitHub; ele já está no `.gitignore`.

### No Streamlit Community Cloud

1. Abra o app e entre em **Settings → Secrets**.
2. Cole o conteúdo no formato do arquivo de exemplo, com a URL real.
3. Salve e reinicie o app, se ele não reiniciar sozinho.

## Rodar localmente com uv

```bash
uv sync
uv run streamlit run main.py
```

## Rodar os testes

```bash
uv run pytest
```

Os testes usam dados inventados e não acessam a planilha real.

## Publicar no Streamlit Community Cloud

1. Suba este projeto para o GitHub.
2. No Streamlit Community Cloud, crie um app apontando para este
   repositório e para o arquivo `main.py`.
3. Configure o segredo `ROMANEIOS_CSV_URL` como descrito acima.
4. O `requirements.txt` diz ao Streamlit Cloud o que instalar.

## Decisões que valem ser entendidas

- **Cache de 10 minutos:** sem ele, cada clique baixaria a planilha de novo.
- **Limpeza tolerante:** linha sem observação, hub ou drive continua válida;
  só sai quem não tem código, transportadora, quantidade ou data.
- **Datas em mais de um formato:** a planilha já teve data sem ano e depois
  passou a ter data completa; o código aceita os dois.
- **Períodos inclusivos:** "Últimos 7 dias" são 7 dias corridos contando o
  último dia com dados, e não 8.
- **"Último dia com dados" em vez de "Hoje":** o relatório olha para o dia
  mais recente da planilha, que nem sempre é o dia de hoje.

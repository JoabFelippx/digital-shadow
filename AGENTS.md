# Orientações de manutenção

Este repositório é uma aplicação de pesquisa do LabSEA. Priorize código Python
simples, nomes claros e responsabilidades separadas. Documentação e textos da
interface são em português. Comentários devem explicar decisões e convenções.

## Estrutura

- `digital_shadow/`: servidor FastAPI, estado dos tópicos e consumidor AMQP.
- `web/client/`: Python executado no navegador por PyScript/Pyodide.
- `web/index.html` e `web/styles/app.css`: apresentação.
- `cena.py` e `main.py`: pontos de entrada pequenos.
- `examples/`: publicadores e exemplos independentes da aplicação.
- `static/`, `data/`, `licenses/`: assets, calibrações e proveniência.
- `tools/`, `tests/`, `k8s/`: manutenção, verificação e implantação.

## Invariantes

- Coordenadas em metros, com Z para cima. Não converter dados de percepção
  arbitrariamente para corrigir uma diferença visual do GLB.
- Usar as calibrações e o mapa originais. Registrar origem e hashes ao importar
  novos assets. Preservar as licenças dos arquivos reaproveitados.
- A seleção dos tópicos é por aba; o canal AMQP pertence à thread consumidora.
- Ausência de mensagens é normal. Manter expiração dos dados e reconexão.
- Conectar juntas apenas dentro do mesmo objeto e tópico; não inferir tracking.
- Testar resultados DOM por valor lógico antes de chamar métodos em um possível
  `JsNull`. Manter vivos os proxies de callbacks usados pelo JavaScript.
- Usar um worker e uma réplica enquanto o estado permanecer em memória.
- Não incluir credenciais em código, manifests, exemplos ou logs. Usar variáveis
  de ambiente e o Secret `rabbitmq-uri`, chave `uri`, existente no PrIS.

## Verificar mudanças

```bash
uv sync --frozen
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest -q
uv run --frozen python tools/verify_assets.py
```

Mudanças no navegador: executar `tools/check_browser.py`; o teste usa dados
simulados e não publica no broker do laboratório. Para mudanças no carregamento
do ambiente, testar também com `--real-model`. Não editar as dependências em
`.venv/` ou `static/vendor/` para corrigir a aplicação.

Atualizar dependências no `pyproject.toml`, depois `uv lock` e
`uv export --frozen --no-dev --no-hashes --no-emit-project -o requirements.txt`.
Manter README e exemplos consistentes com as rotas e opções da interface.

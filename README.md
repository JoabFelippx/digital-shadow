# Digital Shadow · LabSEA

Representação virtual do espaço inteligente do LabSEA. A aplicação consome
`ObjectAnnotations` do PrIS pelo mesmo RabbitMQ usado pelo is-viewer e reúne as
observações em uma cena 3D acessível pelo navegador.

O servidor usa FastAPI e is-wire. No navegador, o código da aplicação é Python,
executado com PyScript/Pyodide e conectado ao Three.js. Cada navegador renderiza
sua própria cena e permite navegação local.

![Cena 3D do LabSEA com painel lateral](docs/images/cena.png)

*Exemplo com observações simuladas de duas fontes.*

## Recursos

- Painel lateral recolhível, com adaptação para telas pequenas.
- Adição e remoção de tópicos, com uma cor por fonte.
- Marcadores `THREE.Points` ou esferas `THREE.InstancedMesh`.
- Conexões das juntas com o mesmo mapa de IDs do is-viewer.
- Modelo GLB do laboratório, mapa, camadas e enquadramento do ambiente.
- Posições e direções de sete câmeras calibradas, com rótulos clicáveis.
- Perspectiva de cada câmera, utilizando suas matrizes intrínsecas e extrínsecas.
- Funcionamento sem publicações e reconexão ao broker.

As observações são consultadas a cada 50 ms, com uma requisição por vez. Quadros
iguais reutilizam o desenho e os buffers crescem conforme a quantidade de juntas.
As origens identificadas pelos metadados `source`, `publisher`, `service`,
`producer` ou `is-source` mantêm quadros separados no mesmo tópico. Sem esses
metadados, vale o último quadro não vazio do tópico. Vazios anônimos preservam
esse quadro até o TTL de três segundos, contado desde sua recepção. Um quadro
vazio com origem identificada limpa somente essa origem. Falhas HTTP breves
preservam o desenho por até o TTL, enquanto o cliente tenta reconectar.

A aplicação integra observações no mesmo referencial espacial. Não realiza
rastreamento persistente, fusão de identidades entre serviços ou controle do
ambiente físico. Os IDs de objetos são usados apenas para manter as conexões
corretas dentro de cada mensagem. Dois serviços podem representar a mesma pessoa
em observações distintas.

## Executar localmente

Requisitos: Python 3.12 ou 3.13, [uv](https://docs.astral.sh/uv/) e navegador com
WebGL. A primeira abertura exige acesso às CDNs do PyScript e do Pyodide; Three.js,
o GLB, o mapa e as calibrações são servidos pelo próprio projeto.

```bash
uv sync --frozen
cp .env.example .env
```

Edite `.env` e configure `BROKER_URI` com a **mesma URI AMQP do is-viewer**.
Também é aceito `IS_URI`, nome usado pelo projeto de referência; `BROKER_URI`
tem prioridade quando ambos estão definidos. Não publique o `.env`.

```bash
uv run --frozen uvicorn main:app --env-file .env --host 127.0.0.1 --port 8080
```

Abra <http://127.0.0.1:8080>. Para disponibilizar na rede do laboratório, use
`--host 0.0.0.0`. O backend HTTP deve ficar na rede de confiança do PrIS;
esta versão não implementa autenticação de usuários.

Para usar pip em um ambiente virtual já criado:

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --env-file .env --host 127.0.0.1 --port 8080
```

Use **um processo e uma réplica**: os últimos quadros e as seleções das abas
ficam na memória. `python -m http.server` não substitui este servidor: as rotas
`/topicos` e `/ponto` dependem da API FastAPI.

### Testar uma publicação

Em outro terminal, com o mesmo `.env`:

```bash
uv run --frozen --env-file .env python publicar_ponto.py \
  --topico Teste.Ponto3D.World3D --x 1 --y 2 --z 1
```

O publicador envia um objeto com um ponto mundial por segundo. Na interface,
adicione o mesmo tópico. O formato está em `examples/publicar_ponto.py`.
As coordenadas devem estar em **metros, com Z para cima**, no referencial das
calibrações. Detecções em pixels precisam ser reconstruídas antes da publicação.

### Navegar e escolher a câmera

Arraste com o botão esquerdo para girar; use o botão central ou direito para
deslocar e a roda para aproximar. A barra superior permite esconder o painel e
enquadrar a cena. `Esc` recolhe o painel.

Em **Ponto de vista**, escolha uma câmera ou clique no rótulo `C1`, `C2`, etc.
A cena passa a usar posição, orientação e projeção calibradas; a navegação fica
bloqueada até voltar a **Navegação livre**. O painel mostra a posição XYZ em metros.
Essa perspectiva é a renderização do modelo pela câmera virtual calibrada;
não inclui o vídeo da câmera física.

As câmeras 1–4 pertencem ao laboratório; 7–9 são referências externas do mapa
original. A existência de uma calibração não implica que a câmera esteja sendo
utilizada nos experimentos ou que seu serviço esteja publicando. Ative **Mapa do
entorno** e clique em **Enquadrar** para visualizar a área externa.

### Configuração

| Variável | Padrão | Uso |
| --- | --- | --- |
| `BROKER_URI` / `IS_URI` | vazio | URI do RabbitMQ do PrIS |
| `TOPICOS` | `Teste.Ponto3D.World3D` | Tópicos iniciais, separados por vírgula |
| `POINTS_TTL` | `3` | Segundos até remover observações sem atualização |
| `CLIENT_TTL` | `30` | Segundos sem consulta até liberar a seleção de uma aba |

Cada aba possui uma seleção independente. As cores, os tópicos e o estado do
painel ficam salvos no navegador. As preferências salvas têm prioridade sobre
`TOPICOS`. Não são aceitos curingas `#` e `*`: adicione tópicos completos.

A consulta das observações ocorre a cada 0,5 s. Trata-se de atualização periódica,
sem garantia de tempo real estrito. Sem publicações, a cena fica aguardando;
sem broker, a página continua disponível e informa o estado da conexão.

## Código e calibrações

Comece por [docs/arquitetura.md](docs/arquitetura.md), que explica o fluxo e sugere
uma ordem de leitura. `cena.py` inicia o cliente; `main.py` expõe o servidor.
A interface está em `web/index.html` e `web/styles/app.css`.

Os NPZ originais, o mapa e a versão JSON estão incluídos: não é necessário ter
um checkout do is-viewer para executar o projeto. Veja
[data/README.md](data/README.md) e [docs/calibracao.md](docs/calibracao.md).

## Docker

```bash
docker build -t digital-shadow:0.1.0 .
docker compose --env-file .env up -d
```

O Compose conecta ao broker existente informado no `.env`. Ele não cria outro
RabbitMQ. Para executar somente a imagem:

```bash
docker run --rm --env-file .env -p 8080:8080 digital-shadow:0.1.0
```

A renderização ocorre no navegador: o servidor e a imagem não precisam de GPU.
A imagem executa como usuário sem privilégios e contém os assets e as calibrações.

## Kubernetes

Os manifests de [k8s/](k8s/) usam o **mesmo Secret `rabbitmq-uri`, chave `uri`,
do is-viewer**. Execute no mesmo namespace em que esse Secret existe. Nenhuma
credencial é armazenada nos manifests.

Antes de implantar, publique a imagem no seu registro e ajuste `images` em
`k8s/kustomization.yaml` para o nome e a versão desse registro. O nome local
`digital-shadow:0.1.0` só funciona se a imagem já estiver disponível nos nós.

```bash
kubectl kustomize k8s/
kubectl -n SEU_NAMESPACE apply -k k8s/
kubectl -n SEU_NAMESPACE rollout status deployment/digital-shadow
```

Acesse `http://IP_DO_NO:30808` ou encaminhe uma porta:

```bash
kubectl -n SEU_NAMESPACE port-forward svc/digital-shadow 8080:8080
```

Mantenha uma réplica e um worker. As sondas HTTP verificam a aplicação;
a ausência de publicações ou uma reconexão ao AMQP não reiniciam o pod.
Os recursos definidos são valores iniciais, a ajustar após medir o uso no LabSEA.

## Verificações e contribuição

```bash
uv sync --frozen
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest -q
uv run --frozen python tools/verify_assets.py
```

Para verificar a interface em Chromium, com observações simuladas e sem broker:

```bash
uv run --frozen playwright install chromium
uv run --frozen python tools/check_browser.py
# Inclui o GLB real, mais lento em renderização por software:
uv run --frozen python tools/check_browser.py --real-model
```

A integração contínua verifica estilo, testes, integridade dos assets e construção
da imagem. Os comandos acima não publicam uma imagem nem implantam no cluster.
Leia [AGENTS.md](AGENTS.md) para as convenções de manutenção.

## Origem e licença

Modelo, mapa, calibrações e convenção de juntas foram reaproveitados do
[is-viewer-sea](https://github.com/LabSEA/is-viewer-sea/tree/labsea-sintetico),
com origem fixada no commit `da19c90069684195fedcfe75de20862e1eb8f577`.
Os hashes estão em `static/origem-assets.json`.

Licença MIT. Os avisos originais foram preservados; veja
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) e [LICENSE](LICENSE).

## Uso do Codex e agradecimentos

O desenvolvimento deste projeto contou com o uso do Codex, da OpenAI, como
ferramenta de apoio à implementação, à revisão do código e à documentação.
O uso da ferramenta foi viabilizado pelo acesso acadêmico disponibilizado pela OpenAI
ao Prof. Dr. Fabio Ricardo Oliveira Bento, que incluiu a minha conta entre os
usuários contemplados. Agradeço ao professor e à OpenAI pela disponibilização
desse recurso.

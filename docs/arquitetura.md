# Como o projeto está organizado

```mermaid
flowchart LR
    A[Serviços de percepção] -->|ObjectAnnotations / AMQP| B[RabbitMQ do PrIS]
    B --> C[BrokerWorker]
    C --> D[TopicState: último quadro por tópico]
    D -->|HTTP /ponto| E[Python no navegador / PyScript]
    E --> F[Three.js / WebGL]
    G[GLB, mapa e calibrações locais] --> E
    E -->|Seleções /topicos| C
```

O servidor mantém um canal AMQP e uma assinatura com a união dos tópicos
selecionados pelas abas ativas. Cada resposta HTTP inclui apenas as fontes
selecionadas pela aba que fez a consulta. Objetos e juntas mantêm seu agrupamento
por mensagem; não há associação temporal de pessoas nem fusão de identidades.

## Ordem sugerida de leitura

1. `web/index.html`: os controles e a área de desenho, sem lógica da aplicação.
2. `cena.py` e `web/client/app.py`: início do cliente e conexão entre os componentes.
3. `web/client/scene.py`: cena, luz, câmera, renderizador e navegação.
4. `web/client/environment.py`: GLB, mapa e posições das câmeras.
5. `web/client/perception.py`: como coordenadas viram marcadores, esferas e linhas.
6. `web/client/topics.py`: seleção das fontes e consulta periódica das observações.
7. `web/client/ui.py` e `preferences.py`: interface, eventos e preferências locais.
8. `web/client/calibration.py`: projeção das coordenadas pela câmera calibrada.
9. `digital_shadow/state.py`, `broker.py` e `app.py`: estado, AMQP e rotas HTTP.

`create_app` permite iniciar uma API isolada com um consumidor simulado para os
testes. O canal AMQP pertence exclusivamente à thread do `BrokerWorker`, que
aplica as mudanças de assinatura. O acesso ao estado compartilhado usa um lock.
Tempo limite em `consume` significa apenas que não chegou mensagem.

## Python no navegador

O Python de `web/client/` roda em Pyodide. Ele não acessa o AMQP diretamente;
consulta a API do mesmo servidor que entregou a página. PyScript disponibiliza os
módulos Three.js declarados em `web/pyscript.json`.

`THREE.Points` agrupa todos os marcadores em uma geometria. `InstancedMesh`
reutiliza a mesma esfera para várias posições. As conexões usam um único
`LineSegments`; cada segmento tem as duas extremidades da mesma pessoa observada
no mesmo tópico. Cores são convertidas pelo Three.js para o espaço linear antes
de preencher os atributos das geometrias.

Os callbacks Python entregues ao JavaScript precisam de `create_proxy` e de uma
referência mantida viva. `to_js` converte listas e dicionários. Resultados de
consultas DOM podem ser `JsNull`: use teste de valor lógico antes de chamar métodos.

## Limites e próximos passos

O fluxo é físico → representação virtual, sem atuação de volta no ambiente.
Atualizações chegam por consulta HTTP a cada 0,5 s. O último quadro por tópico é
substituído; não há sincronização temporal entre serviços ou armazenamento
histórico. A integração pressupõe coordenadas mundiais no mesmo referencial.

Escalar para múltiplos workers exige compartilhar estado e seleção de tópicos
entre os processos. Incluir vídeo, login ou histórico exige componentes adicionais;
nenhum desses recursos é necessário para executar esta versão.

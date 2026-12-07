# Créditos de terceiros

Este projeto reaproveita a cena, o mapa, o modelo do LabSEA, as calibrações e a
convenção de conexões das juntas do [is-viewer-sea](https://github.com/LabSEA/is-viewer-sea),
branch `labsea-sintetico`, commit `da19c90069684195fedcfe75de20862e1eb8f577`.
A licença MIT original está preservada em `licenses/is-viewer-LICENSE.txt`.
As URLs, tamanhos e hashes dos arquivos importados estão em `static/origem-assets.json`.

Three.js 0.180.0 e os complementos OrbitControls/GLTFLoader/BufferGeometryUtils
foram copiados desse mesmo commit. A licença está em `static/vendor/three/LICENSE`.
Esses arquivos são dependências JavaScript; o código da aplicação é Python.

PyScript 0.7.31 e o runtime Pyodide são carregados pelo navegador a partir de
CDNs, conforme `web/index.html`. Seus componentes mantêm suas respectivas licenças;
não são incorporados à imagem Docker. Consulte os projetos
[PyScript](https://github.com/pyscript/pyscript) e [Pyodide](https://github.com/pyodide/pyodide).

As bibliotecas Python instaladas por `requirements.txt` mantêm suas licenças.

# Dados do ambiente

Arquivos copiados do is-viewer-sea, branch `labsea-sintetico`, commit
`da19c90069684195fedcfe75de20862e1eb8f577`:

- `calibrations/calib_rt{1,2,3,4,7,8,9}.npz`: calibrações das sete câmeras presentes
  no JSON da cena do projeto de referência.
- `map_B3A1.npz`: mapa original, preservado para estudo e proveniência.
- `../static/world3d-scene.json`: conversão do mapa e das calibrações, usada no navegador.
- `../static/models/labsea.glb`: modelo visual do laboratório.

URLs e hashes SHA-256: `../static/origem-assets.json`.
Licença original: `../licenses/is-viewer-LICENSE.txt`.

A aplicação não precisa do is-viewer instalado e não lê NPZ no navegador.
Os arquivos incluídos não demonstram quais câmeras participam de um experimento;
isso depende da seleção dos serviços e dos tópicos consumidos.

Consulte `../docs/calibracao.md` para as convenções e os limites da perspectiva.

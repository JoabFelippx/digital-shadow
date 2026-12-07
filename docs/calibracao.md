# Calibrações, posições e perspectiva

O JSON `static/world3d-scene.json` é o mesmo asset versionado no is-viewer.
Seus campos incluem as posições, direções e matrizes das câmeras 1, 2, 3, 4, 7, 8
e 9. Os respectivos NPZ originais estão em `data/calibrations/`.

## Convenções

- Mundo: metros, eixo Z para cima.
- O GLB é rotacionado em +π/2 no eixo X para converter Y-up em Z-up.
- `rt` / `world_to_camera`: transforma coordenadas do mundo para a câmera.
- Centro da câmera: translação da inversa homogênea de `rt`, equivalente a `-Rᵀt`
  para uma rotação ortonormal.
- `nK` / `intrinsics.undistorted`: matriz intrínseca da imagem sem distorção.
- Câmera OpenCV: X à direita, Y para baixo, Z para frente. Three.js: X à direita,
  Y para cima, direção de visão ao longo de -Z.

A base da câmera virtual usa `R[0]`, `-R[1]`, `-R[2]`. A matriz de projeção usa
`fx`, `fy`, `cx`, `cy` e skew de `nK`, preservando o deslocamento do ponto principal.
A imagem é enquadrada sem deformar sua proporção quando o painel é recolhido ou
a janela muda de tamanho. Voltar à navegação livre recupera a vista anterior.

As calibrações 1–4 informam imagem de 1280×720. Os NPZ 7–9 incluem `w` e `h`
associados à ROI, e o JSON registra `image_size: null`. Para esses casos, esta
versão usa **1280×720** como resolução de referência. Confirme essa resolução
antes de utilizar as perspectivas externas para avaliação quantitativa.
A renderização usa a imagem sem distorção, sem aplicar os coeficientes de lente;
não se deve compará-la diretamente ao vídeo bruto sem considerar a retificação.

## Conferir ou exportar

```bash
uv run --frozen python tools/verify_assets.py
uv run --frozen python tools/export_calibrations.py --output /tmp/world3d-scene.json
```

O exportador lê os NPZ com `allow_pickle=False`, atualiza as câmeras e mantém o
mapa já convertido. O mapa NPZ original é mantido para proveniência; a aplicação
usa os polígonos do JSON, sem desserializar os objetos Python desse NPZ.

Os testes comparam posições, matrizes e intrínsecos com os NPZ, verificam a
projeção matemática e exercitam a projeção Three.js das sete câmeras no navegador.

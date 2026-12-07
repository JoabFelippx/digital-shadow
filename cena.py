"""Entrada do navegador, executada pelo PyScript.

A aplicação está dividida em web/client/: app.py conecta os componentes;
scene.py e calibration.py controlam a câmera; environment.py carrega o LabSEA;
perception.py desenha os dados; topics.py e ui.py cuidam das interações.
"""

from client.app import iniciar

# Manter a referência preserva callbacks, tarefas e o estado da aplicação.
aplicacao = iniciar()

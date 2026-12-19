# BudPointer: Contexto para Agentes (Histórico e Regras)

Este arquivo serve como memória principal do projeto para orientar sessões futuras de agentes assistentes.

## Histórico do Projeto
* **Início**: O projeto começou como `MotionHead`, uma tentativa de extrair os quaternions (dados espaciais 3D) dos Galaxy Buds 2 Pro via Bluetooth SPP para girar um cubo 3D no navegador usando Three.js.
* **Descobertas Técnicas**:
  * Descobrimos que decodificar a porta SPP e lidar com as threads gerava atrasos. Movimentamos a conversão Quaternion -> Euler para frente e para trás, até estabilizarmos a leitura matemática e extrairmos Pitch, Yaw e Roll com sucesso.
  * O fone Esquerdo e Direito emitem dados em pacotes cujo ID é identificado pelo 9º byte da payload (`payload[8]`).
* **Pivô (Pivot)**: Durante os testes, o usuário teve uma grande ideia: abandonar o modelo 3D no navegador e usar o rastreamento do fone como um **Air Mouse para apresentações de PowerPoint**. 
* **Abordagem Atual**:
  * O projeto foi renomeado para **BudPointer**.
  * Usamos `pynput` para traduzir Pitch e Yaw (Rotação da cabeça/mão) em movimentos absolutos do Mouse do sistema.
  * Para passar os slides, percebemos que o Galaxy Buds envia as ações de toque nativamente como Teclas Multimídia do Windows (AVRCP). Então, em vez de decodificar o toque pelo pacote Bluetooth obscuro, simplesmente interceptamos `Media Play/Pause` (1 toque) e `Media Next Track` (2 toques) via `pynput`, emitindo `Right Arrow` e `Left Arrow` no lugar.

## Regras e Diretrizes para Modificações Futuras
1. **Mapeamento de Mouse**: O cálculo matemático em `server.py` (`process_movement()`) converte ângulos em pixels na tela. Lembre-se de que o modo "Na Mão" e "Na Cabeça" invertem os eixos (Pitch/Yaw) que devem ser usados para X e Y. Se o usuário pedir para calibrar isso, altere a multiplicação lá.
2. **Desempenho**: NUNCA coloque `time.sleep()` ou filtros complexos dentro do laço principal do `bluetooth_task`. Isso trava a bufferização de leitura do UWP Bluetooth e causa perda de conexão. Mantenha o loop o mais enxuto possível.
3. **Teclas Multimídia**: Se você precisar mudar o que os toques do fone fazem, edite a função `on_press` do listener de teclado do `pynput` no `server.py`.

## Tecnologias Usadas
* **Python**: Backend principal.
* **WinRT**: Acesso à API nativa de dispositivos Bluetooth do Windows (RFCOMM SPP).
* **Pynput**: Interceptação e simulação de Mouse e Teclado.
* **WebSockets / HTML / CSS Vanilla**: Painel de Controle rodando localmente (UI limpa).

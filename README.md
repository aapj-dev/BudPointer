<div align="center">

<img src="assets/logo.png" alt="Logo do BudPointer" width="128" />

# BudPointer

**Transforme seus Galaxy Buds em um apresentador de slides e air mouse sem fio para Windows.**

[![Status: Beta](https://img.shields.io/badge/status-beta-3b82f6?style=flat-square)](https://github.com/aapj-dev/BudPointer)
[![Plataforma: Windows 10/11](https://img.shields.io/badge/plataforma-Windows%2010%2F11-0078d4?style=flat-square)](https://www.microsoft.com/windows)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab?style=flat-square)](https://www.python.org/)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-10b981?style=flat-square)](LICENSE)

</div>

---

O **BudPointer** conecta diretamente ao serviço Bluetooth SPP dos Samsung Galaxy Buds no Windows, lê os sensores inerciais (giroscópio/acelerômetro) em tempo real e converte os movimentos em controle do cursor. Além disso, reaproveita os toques capacitivos do próprio fone para avançar slides, retroceder e ativar tela preta em apresentações — sem precisar de um passador de slides dedicado.

> [!NOTE]
> **Lançamento Beta:** o BudPointer está funcional e aberto para testes da comunidade. O fluxo principal foi desenvolvido e validado com **Galaxy Buds2 Pro** no Windows 10/11. Relatos de compatibilidade com outros modelos da linha Galaxy Buds são muito bem-vindos via [Issues](https://github.com/aapj-dev/BudPointer/issues).

<p align="center">
  <img src="assets/panel-preview.png" alt="Painel de controle web do BudPointer" width="540" />
</p>

## Principais recursos

- **Air Mouse (Laser Virtual):** aponte para a tela usando o fone na mão (estilo controle remoto) ou usando-o na orelha.
- **Dois modos de orientação:** alterne entre **Na Mão** e **Na Cabeça** com ajuste automático do mapeamento dos eixos.
- **Controle nativo de slides:** intercepta comandos multimídia Bluetooth (AVRCP) do sistema para troca de slides com baixa latência.
- **Gatilho de segurança (`F12`):** o movimento do cursor inicia **pausado** por padrão. Pressione `F12` para ligar/desligar o ponteiro quando quiser usar o computador normalmente.
- **Painel web em tempo real:** ajuste sensibilidade independente dos eixos X/Y, modo de uso e escolha qual fone controla o cursor via WebSocket local (`ws://localhost:8765`).
- **Filtro por fone:** utilize ambos os fones ou restrinja o movimento do cursor apenas ao lado esquerdo (ID `0`) ou direito (ID `1`).

## Controles

| Ação | Comando | Tecla enviada |
| --- | --- | --- |
| Ativar / Pausar Air Mouse | `F12` | — |
| Próximo slide | `1 toque` no fone | `Seta Direita` |
| Slide anterior | `2 toques` rápidos no fone | `Seta Esquerda` |
| Tela preta (PowerPoint) | `3 toques` rápidos no fone | `B` |

> [!TIP]
> No PowerPoint, ative o **Apontador Laser** (`Ctrl + L`) durante a apresentação para usar o cursor controlado pelo BudPointer como um laser virtual na tela.

## Requisitos

- **Sistema operacional:** Windows 10 ou Windows 11 com Bluetooth ativo.
- **Python:** 3.10 ou superior.
- **Hardware:** fones Samsung Galaxy Buds com suporte a dados espaciais / áudio espacial (testado com Galaxy Buds2 Pro) já pareados com o Windows.
- **Navegador moderno:** para abrir o painel de controle (`index.html`).

## Instalação

1. Clone o repositório:

   ```bash
   git clone https://github.com/aapj-dev/BudPointer.git
   cd BudPointer
   ```

2. (Opcional, recomendado) Crie e ative um ambiente virtual:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

## Como usar

1. **Pareie seus Galaxy Buds** com o Windows e mantenha-os **fora do estojo** (na mão ou na orelha).
2. **Inicie o servidor** no terminal:

   ```bash
   python server.py
   ```

   O terminal deve exibir o nome do fone detectado, o endereço MAC e confirmar a conexão Bluetooth e o servidor WebSocket em `ws://localhost:8765`.
3. **Abra o painel de controle:** dê um duplo clique em `index.html` (ou abra no navegador) para visualizar o status da conexão e ajustar:
   - **Modo de Uso** (`Na Mão` ou `Na Cabeça`)
   - **Sensibilidade X / Y** (1 a 100)
   - **Filtro de Fone** (`Ambos`, `Esquerdo` ou `Direito`)
4. **Inicie sua apresentação** (PowerPoint, Google Slides, Keynote Web, PDF, etc.) e pressione **`F12`** para ativar o ponteiro.

Para encerrar, pressione `Ctrl + C` no terminal.

## Como funciona

O `server.py` localiza o dispositivo Galaxy Buds pareado no Registro do Windows e abre uma conexão RFCOMM/SPP com o serviço `GEARMANAGER` (`2e73a4ad-332d-41fc-90e2-16bef06523f2`) usando a API WinRT.

```mermaid
flowchart LR
    A["Galaxy Buds (IMU)"] -->|Bluetooth SPP / Quaternions| B["server.py (WinRT)"]
    A -->|Bluetooth AVRCP / Toques| C["Listener de teclado (pynput)"]
    B -->|Euler: Pitch / Yaw / Roll| D["Controle do mouse (pynput)"]
    C -->|Setas / Tecla B| E["PowerPoint / Slides"]
    B <-->|WebSocket localhost:8765| F["Painel Web (index.html)"]
```

- Os pacotes de dados espaciais (`MSG_SPATIAL_AUDIO_DATA = 194`, evento `DID_BUDGRV = 32`) carregam quaternions que são convertidos para ângulos de Euler (`roll`, `pitch`, `yaw`).
- O movimento é calculado por delta relativo, com tratamento de salto de ±180° e zona morta para reduzir tremores.
- Os toques no fone são capturados como teclas multimídia do Windows (`media_play_pause`, `media_next`, `media_previous`), evitando decodificação proprietária extra e mantendo resposta imediata.

## Solução de problemas

- **"Nenhum Galaxy Buds pareado foi encontrado":**
  Verifique se o fone está pareado nas configurações de Bluetooth do Windows e rode o utilitário de diagnóstico para listar os dispositivos encontrados:

  ```bash
  python tools/find_buds.py
  ```

- **Falha ao abrir socket ou acesso negado:**
  - Retire os fones do estojo antes de iniciar o `server.py`.
  - Feche outros aplicativos que possam estar ocupando o canal SPP do Galaxy Buds (como clientes de gerenciamento de fones).
  - Se necessário, remova e pareie novamente o fone no Windows.

- **Painel mostra "Desconectado":**
  Confirme se `python server.py` continua em execução no terminal e se nenhum firewall local está bloqueando `127.0.0.1:8765`.

- **Cursor muito rápido, lento ou invertido:**
  Ajuste os sliders **Eixo X** e **Eixo Y** no painel e confirme se o modo selecionado (**Na Mão** ou **Na Cabeça**) corresponde à forma como você está segurando o fone.

## Estrutura do projeto

```text
BudPointer/
├── assets/
│   ├── logo.png            # Logo oficial do projeto
│   └── panel-preview.png   # Screenshot do painel web
├── tools/
│   └── find_buds.py        # Utilitário para listar dispositivos Bluetooth pareados
├── server.py               # Servidor Bluetooth SPP (WinRT), mouse/teclado e WebSocket
├── index.html              # Painel web de controle e telemetria
├── style.css               # Estilos do painel web
├── requirements.txt        # Dependências Python
├── CONTRIBUTING.md         # Guia de contribuição e relato de compatibilidade
└── LICENSE                 # Licença MIT
```

## Roadmap

- [ ] Atalho de ativação/desativação configurável pelo painel
- [ ] Botão de calibração / inversão de eixos direto na interface
- [ ] Empacotamento como executável standalone para Windows (`.exe`)
- [ ] Tabela de compatibilidade confirmada pela comunidade para outros modelos Galaxy Buds
- [ ] Suporte a perfis de atalhos personalizados (PowerPoint, Google Slides, PDF)

## Como contribuir

Contribuições são muito bem-vindas! Veja o guia completo em [CONTRIBUTING.md](CONTRIBUTING.md) para abrir Issues de bugs/compatibilidade ou enviar Pull Requests.

## Créditos e referências

- A pesquisa do protocolo Bluetooth SPP e dos pacotes de dados espaciais dos Galaxy Buds foi inspirada pelos projetos open source [timschneeb/GalaxyBudsClient](https://github.com/timschneeb/GalaxyBudsClient) e [timschneeb/BudsPro-Headtracking](https://github.com/timschneeb/BudsPro-Headtracking).

## Aviso legal

Este é um projeto independente e experimental, **não afiliado, endossado ou mantido pela Samsung Electronics**. "Galaxy Buds" é marca registrada de seus respectivos proprietários.

## Licença

Distribuído sob a licença **MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

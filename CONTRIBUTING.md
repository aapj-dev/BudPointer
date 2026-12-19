# Como contribuir com o BudPointer

Obrigado pelo interesse em ajudar a evoluir o **BudPointer**! O projeto está em fase **Beta**, então relatos de compatibilidade, melhorias de calibração e correções de bugs são muito bem-vindos.

## Como reportar bugs ou compatibilidade

Abra uma [Issue](https://github.com/aapj-dev/BudPointer/issues) informando:

1. **Modelo do fone** (ex.: Galaxy Buds2 Pro, Galaxy Buds Pro, etc.) e versão do firmware, se souber.
2. **Versão do Windows** (10 ou 11) e **versão do Python**.
3. **Passos para reproduzir** o problema e a saída exibida no terminal ao rodar `python server.py`.
4. Se o fone não for encontrado automaticamente, inclua o resultado de `python tools/find_buds.py` (lembre-se de ocultar seu endereço MAC antes de publicar).

## Como enviar Pull Requests

1. Faça um fork do repositório e crie uma branch para sua alteração (`git checkout -b feat/minha-melhoria`).
2. Mantenha o código simples e evite adicionar `time.sleep()` ou operações pesadas dentro do loop principal de leitura Bluetooth (`bluetooth_task` em `server.py`), pois isso pode causar perda de pacotes ou desconexão.
3. Teste suas alterações em um ambiente Windows com um Galaxy Buds pareado.
4. Abra um Pull Request descrevendo claramente o problema resolvido e como testou.

## Licença

Ao contribuir, você concorda que suas contribuições serão licenciadas sob a [Licença MIT](LICENSE).

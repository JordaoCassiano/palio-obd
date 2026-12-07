# Orientações para sessões do Codex

## Ao abrir este projeto

Leia primeiro `PROECT_STATUS.md`. Ele reúne identificação do veículo, arquitetura, decisões, experimentos e pendências. Confira `git status --short --branch` antes de editar. A meta é um painel de leitura em tempo real, primeiro no computador e depois em uma pequena tela no veículo. A tarefa aberta é identificar a central do motor pela tomada de diagnóstico e, após resposta válida, obter rotação e temperatura com unidades e log reproduzível.

O ponto de entrada principal é `teste_garagem.py`. Preserve o fluxo offline do Terminal do Mac, a porta aberta na transição para MAR e a distinção entre resposta local do ELM e resposta da ECU. Use `obd_usb.py` para consultar o protótipo inicial. No Windows, o teste de referência usa MultiECUScan. Ao portar o Python, concentre as diferenças de plataforma no transporte serial e preserve a lógica dos comandos.

## Experimentos no veículo

- Faça somente identificação e leitura de dados pela tomada de diagnóstico, com consentimento do operador presente, veículo estacionado, freio de mão acionado e motor desligado. Comece com a chave desligada. Solicite MAR na etapa de leitura. Oriente desligar a chave ao terminar.
- Mantenha os comandos predefinidos e auditáveis. O escopo exclui apagar falhas, acionar atuadores, escrever memória, reprogramar módulos, alterar parâmetros adaptativos ou interagir com imobilizador, airbag e ABS. Evite sondagem indiscriminada de endereços e pontes nos terminais.
- Registre perfil, comando, resposta e tempo limite. Uma resposta ao ATI identifica o adaptador. Documente separadamente uma resposta da ECU, uma recusa do adaptador e um tempo esgotado. Pare se a conexão física cair.
- Para mudanças de protocolo, informe a hipótese e o resultado que distinguiria as causas. Valide a lógica primeiro em simulação. A validação física deve especificar computador, interface, perfil, posição da chave e resultado.

## Antes de compartilhar

Atualize o estado com uma síntese anonimizada dos novos resultados e o próximo teste. Use apenas evidência necessária. Logs locais incluem caminhos pessoais, nomes de dispositivos próximos e bytes de diagnóstico. Mantenha logs, fotos, identificadores do veículo, códigos de barras, números de série, licenças e credenciais fora do Git. Revise arquivos novos e o diff preparado antes de cada commit. O repositório é destinado à publicação pública. Compartilhe apenas código, documentação e resultados anonimizados.

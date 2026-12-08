# Diagnóstico do Palio Weekend pela USB

Projeto de um painel complementar para o Fiat Palio Weekend 2002 1.6 16V Torque. A meta é visualizar dados da central em tempo real no computador e depois em uma pequena tela instalada no carro. O projeto documenta os testes para quem tem um Palio semelhante ou quer desenvolver interfaces de diagnóstico para veículos mais antigos. O computador já conversa com o adaptador ELM. Obter a primeira resposta da central é o objetivo em aberto.

Comece por [PROECT_STATUS.md](PROECT_STATUS.md) para os resultados de bancada e pelo [AGENTS.md](AGENTS.md) para as orientações de desenvolvimento.

## Protótipo do painel

Abra [painel.html](painel.html) no navegador do Mac ou do Windows. O protótipo funciona offline. Use os cenários de marcha lenta, trajeto urbano e aquecimento, ou simule uma interrupção para observar a indicação de perda de sinal.

## Uso no Mac

A partir da raiz do clone, com Python 3.11, é possível listar as opções sem abrir a porta serial. O segundo comando identifica o scanner por USB, sem precisar conectar o carro.

```sh
python3 teste_garagem.py --help
python3 teste_garagem.py --so-usb --baud 38400
```

Para reproduzir o último experimento, com o carro estacionado e a chave desligada, execute `python3 teste_garagem.py --legado --baud 38400`. O programa orienta quando virar para MAR. Deixe o motor desligado. Cada execução cria um log privado ao lado do script. Os testes de garagem funcionam offline.

## Uso no Windows

Neste notebook, abra `garagem_windows.cmd` com dois cliques. O lançador usa o Python do SPSS e a cópia local do pySerial em `work/pyserial`. Em outro PC, prepare antes de ir para a garagem com Python e `python -m pip install pyserial==3.5`.

1. Feche o MultiECUScan. Estacione, acione o freio de mão e deixe motor e chave desligados. Conecte USB e OBD.
2. Abra o lançador. Ele detecta uma única porta USB e começa a 38.400 baud. Se houver várias, execute no terminal desta pasta `garagem_windows.cmd --porta COM7`, substituindo COM7 pela porta do scanner.
3. Responda `s` somente quando as condições descritas estiverem atendidas. Aguarde o minuto em STOP. O roteiro mostra a tensão reportada pelo adaptador no início, no meio e no fim da espera. Quando pedir MAR, vire a chave sem dar partida, observe a luz de injeção e confirme. O roteiro registra outra leitura de tensão e inicia a identificação. Ao fim, desligue a chave e informe se viu a luz acender.
4. O roteiro testa identificação KWP rápida e lenta, depois procura suporte OBD nos perfis ISO 9141 lento, KWP lento e KWP rápido se necessário. Uma resposta KWP positiva ou negativa encerra a busca. Uma máscara OBD válida permite ler somente os sinais anunciados. Um timeout sem prompt ou falha física encerra a rodada.
5. Desligue a chave ao terminar ou cancelar com Ctrl+C. Guarde o último `garagem_*.log` nesta pasta. Ele contém horários, perfis, comandos, respostas e prazos. Traga o log para análise privada quando voltar a ter internet.

## Desenvolver no Mac e no Windows

Clone o repositório pelo botão **Code** no GitHub e abra a pasta clonada no Codex. Use `git pull --ff-only` antes de editar. Revise o diff antes de enviar commits. Use branches separadas se trabalhar nos dois computadores ao mesmo tempo.

## Compartilhar resultados

Ao relatar um teste, inclua ano e motorização, modelo da central, adaptador, sistema operacional, perfil de diagnóstico e uma síntese do resultado. Resuma as respostas relevantes e mantenha logs brutos e identificadores do veículo fora de issues e commits. Siga as orientações de leitura em [AGENTS.md](AGENTS.md).

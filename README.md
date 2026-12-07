# Diagnóstico do Palio Weekend pela USB

Experimento de leitura da injeção de um Palio Weekend 2002 1.6 16V Torque com scanner USB compatível com comandos ELM. O projeto documenta os testes para quem tem um Palio semelhante ou quer desenvolver interfaces de diagnóstico para veículos mais antigos. O Mac já conversa com o scanner. Obter a primeira resposta da central é o objetivo em aberto.

Comece por [PROECT_STATUS.md](PROECT_STATUS.md) para os resultados de bancada e pelo [AGENTS.md](AGENTS.md) para as orientações de desenvolvimento.

## Uso no Mac

A partir da raiz do clone, com Python 3.11, é possível listar as opções sem abrir a porta serial. O segundo comando identifica o scanner por USB, sem precisar conectar o carro.

```sh
python3 teste_garagem.py --help
python3 teste_garagem.py --so-usb --baud 38400
```

Para reproduzir o último experimento, com o carro estacionado e a chave desligada, execute `python3 teste_garagem.py --legado --baud 38400`. O programa orienta quando virar para MAR. Deixe o motor desligado. Cada execução cria um log privado ao lado do script. Os testes de garagem funcionam offline.

## Uso no Windows

Use o clone para editar o Python, consultar o histórico e registrar resultados. As rotinas seriais atuais dependem de APIs POSIX específicas do macOS. No PC, a referência para o teste físico é o MultiECUScan com o mesmo scanner. O procedimento está no arquivo de estado.

## Desenvolver no Mac e no Windows

Clone o repositório pelo botão **Code** no GitHub e abra a pasta clonada no Codex. Use `git pull --ff-only` antes de editar. Revise o diff antes de enviar commits. Use branches separadas se trabalhar nos dois computadores ao mesmo tempo.

## Compartilhar resultados

Ao relatar um teste, inclua ano e motorização, modelo da central, adaptador, sistema operacional, perfil de diagnóstico e uma síntese do resultado. Resuma as respostas relevantes e mantenha logs brutos e identificadores do veículo fora de issues e commits. Siga as orientações de leitura em [AGENTS.md](AGENTS.md).

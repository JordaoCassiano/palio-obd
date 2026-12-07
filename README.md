# Diagnóstico do Palio Weekend pela USB

Experimento de leitura da injeção de um Palio Weekend 2002 1.6 16V Torque com scanner USB compatível com comandos ELM. O Mac já conversa com o scanner. Obter a primeira resposta da central é o objetivo em aberto.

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

## Sincronizar com GitHub privado

Este repositório começa local. Quando decidir publicá-lo, com a GitHub CLI autenticada na sua conta, execute na raiz do repositório:

```sh
gh repo create palio-obd --private --source=. --remote=origin --push
gh repo view --json visibility
```

Confira que a visibilidade consta como `PRIVATE`. No segundo computador, autentique a GitHub CLI e use `gh repo clone DONO/palio-obd`, substituindo `DONO` pelo usuário ou organização. Abra a pasta clonada no Codex. Antes de cada sessão, use `git pull --ff-only`. Ao concluir, revise `git diff --cached`, faça commit das mudanças intencionais e use `git push`. Se os dois computadores forem editar simultaneamente, use branches distintas.

O histórico inicial usa identidade técnica local. Nos commits futuros, configure o nome desejado e seu endereço de e-mail privado noreply do GitHub. Guarde a autenticação no gerenciador de credenciais do sistema.

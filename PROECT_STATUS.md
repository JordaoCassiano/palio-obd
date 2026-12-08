# Estado do projeto — 7 de dezembro de 2026

**Último resultado físico.** No Windows, o ELM reportou 12,5 V nas três leituras em STOP (0, 30 e 60 s) e 11,8 V após confirmação de MAR. Os cinco perfis repetiram as falhas de BUS INIT anteriores: 0,37–0,38 s nos rápidos e 2,73–2,74 s nos lentos. Sem identificação da ECU ou dados de temperatura e rotação.

**Correção do relato do painel.** O proprietário confirmou que a luz de injeção acende ao colocar a chave em MAR, antes da partida, e apaga depois que o motor liga. Este relato corrige a indicação anterior de que a luz não acendia.

## Veículo, interface e objetivo

Fiat Palio Weekend 2002, motor 1.6 16V Torque. A apostila técnica de 2002 associa essa denominação ao sistema de injeção 49FB. O catálogo Mahle emprega Sevel em aplicações anteriores do Palio 1.6 16V. A etiqueta fotografada foi lida como `49FB.T1`, compatível com a família Magneti Marelli IAW 49F. Essa identificação é visual. A tomada junto aos fusíveis tem 16 posições e aparenta ter contato na posição 7, associada à K-line. A continuidade até a central ainda não foi medida.

Scanner rotulado “OBDII Interface USB V1.5”. Resposta a `ATI` igual a `ELM327 v2.1`. A identificação declarada não comprova implementação integral dos comandos. O objetivo inicial é estabelecer comunicação de leitura com o motor, primeiro identificando a central e depois consultando os sinais que ela efetivamente disponibiliza.

## Painel em tempo real

O objetivo é apresentar dados da central em um painel complementar, primeiro no computador e depois em uma pequena tela instalada no Palio. A leitura funciona localmente. Os primeiros sinais candidatos são rotação e temperatura do líquido de arrefecimento, conforme o suporte da central.

1. **Comunicação.** Assim que o KKL 409.1 USB chegar, usar o perfil IAW 49F no MultiECUScan para tentar identificar a central. A comunicação com a ECU segue pendente.
2. **Coleta.** Depois de identificar a central, implementar consultas de leitura dos sinais confirmados. Medir a cadência de atualização e registrar valor, unidade e horário da última amostra. A coleta deve sinalizar perda de comunicação ao painel.
3. **Painel no computador.** O arquivo `painel.html` apresenta rotação e temperatura em três cenários simulados e sinaliza a perda de dados. Falta validar a apresentação com leituras da central.
4. **Tela no carro.** Definir tamanho, plataforma e montagem depois de validar a coleta. Testar legibilidade, alimentação e comportamento da tela ao ligar e desligar a chave.

A arquitetura planejada mantém a coleta e a decodificação independentes da interface visual, para usar a mesma fonte de dados na versão de computador e na tela embarcada.

## Arquitetura e decisões

| Componente | Responsabilidade |
| --- | --- |
| `obd_usb.py` | Protótipo inicial para listar portas do Mac, identificar o ELM e opcionalmente consultar `0100`. |
| `teste_garagem.py` | CLI offline principal. Descobre portas USB, configura comunicação serial, conduz o operador e registra TX, RX e tempos. |
| Transporte | Biblioteca padrão do Python, com `termios`, `tty`, `os` e `select`. Comandos ASCII terminados por retorno de carro, leitura até o prompt `>` do ELM, com prazo limitado. |
| Dados | `0100` solicita a máscara dos PIDs básicos. Uma resposta válida permite consultar temperatura (`0105`) e rotação (`010C`) quando anunciadas. |
| Evidência | Cada execução da rotina principal cria `garagem_*.log` ao lado do script. Só as conclusões anonimizadas são versionadas. |

O modo padrão usa a detecção automática do ELM. `--so-usb` consulta a identidade do adaptador. `--fiat-kline` tenta identificação KWP com `1A80`. `--sonda-kline` verifica tensão e inicialização rápida explícita. `--legado` compara os perfis ISO 9141-2 e ISO 14230-4 e procura uma negociação lenta explícita. São hipóteses de diagnóstico. O endereço experimental `0x10` e o serviço de identificação ainda precisam de confirmação nesta variante.

Mantivemos a conexão serial aberta na transição para MAR depois de observar falhas ao reabrir a porta. Usamos 38.400 baud entre computador e adaptador. A inicialização lenta a 5 baud ocorre no lado do veículo. Uma alteração de cada vez permite comparar resultados.

## Experimentos realizados

Rodadas de 7 de dezembro de 2026. Horários locais aproximados permitem ao proprietário localizar os logs privados no Mac.

| Hora | Condição ou teste | Resultado observado |
| --- | --- | --- |
| 10h24–10h47 | USB isolado e primeiras tentativas com a chave desligada e em MAR | `ATI` respondeu a 38.400 baud às 10h24 e 10h46. Houve também timeouts com e sem o carro e uma rodada sem resposta nas cinco taxas. A porta enumerada mudou após reconexão. |
| 10h48–10h49 | Identificação antes e depois de MAR | Uma rodada respondeu com chave desligada e ficou muda na reabertura. Outra ficou muda nas duas etapas. A causa da intermitência segue aberta. |
| 10h50 | Mesma porta aberta até MAR, seleção automática, `0100` | ELM respondeu em MAR. `SEARCHING...` seguido de `UNABLE TO CONNECT`. `ATDP` indicou `AUTO`. |
| 11h01 | KWP físico em 0x10, cabeçalho `8110F1`, pedido `1A80` | Inicializações rápida e lenta resultaram em falha de BUS INIT. Nenhuma resposta positiva ou negativa da ECU. |
| 11h03 | `ATRV` e inicialização explícita rápida | Adaptador reportou 12,1 V e devolveu `?` para `ATFI` no protocolo 5. A rotina encerrou antes de testar o segundo endereço. |
| 11h09 | Perfis 3, 4 e 5 com `0100`. Em seguida, endereço lento 0x10 | ISO 9141-2 e KWP lentos falharam em cerca de 2,74 s, KWP rápido em 0,38 s. `ATSI` recebeu `?`. Tensão reportada de 12,1 V. A ECU não forneceu palavras-chave nem PIDs. |

As simulações de desenvolvimento verificaram identificação do adaptador, decodificação dos PIDs e caminhos de recusa e timeout. Os valores simulados não representam medições do veículo. O `?` veio do scanner. A tensão reportada por ele também não verifica o fio de dados.

**Windows 11, USB isolado.** O Windows enumerou o scanner como porta COM com o driver nativo `usbser.inf`. A 38.400 baud, com prazo de 2 s, `ATI` retornou `ELM327 v2.1` e o prompt `>` em 67 ms. O lado OBD estava desconectado do carro.

**MultiECUScan 5.5E FREE, USB isolado.** Com interface ELM327 USB, `COM7` e 38.400 baud, duas tentativas do teste de interface mostraram `COMMAND: ATZ` seguido de tempo esgotado, sem informar o prazo configurado. O Windows continuou enumerando `COM7` depois da segunda tentativa. Fora do programa, à mesma taxa, o primeiro `ATI` esgotou o prazo de 2 s. Em uma rodada com a porta mantida aberta, após um primeiro `ATI` também sem resposta em 2 s, a sequência foi `ATI` em 32 ms, `ATZ` em 302 ms e `ATI` em 66 ms. Os três retornaram `ELM327 v2.1` e o prompt `>`. O primeiro comando pode falhar após abrir a porta. A causa segue pendente.

**MultiECUScan 5.5E FREE, USB e OBD com chave desligada.** No Windows 11, com ELM327 USB, `COM7` e 38.400 baud, os 14 comandos do teste de interface, de `ATZ` a `ATBI`, retornaram `?` e o prompt `>`, inclusive `ATI` e `ATE0`. O programa exibiu aviso de incompatibilidade com ELM327 1.3 e de indisponibilidade para módulos CAN. A diferença em relação ao USB isolado foi de tempo esgotado para recusa dos comandos. Depois, na mesma porta e taxa, o primeiro `ATI` direto esgotou o prazo de 2 s e o segundo retornou `ELM327 v2.1` e `>` em 40 ms. O teste de interface avaliou o adaptador. A sessão de identificação da ECU em MAR não foi realizada nessa rodada.

**Comparação pela serial direta, USB e OBD com chave desligada.** Em `COM7`, a 38.400 baud, o primeiro `ATI` esgotou o prazo de 2 s. Mantendo a porta aberta, `ATI` retornou `ELM327 v2.1` em 74 ms, `ATZ` retornou a mesma identificação em 282 ms (prazo de 5 s) e outro `ATI` respondeu em 58 ms. `ATRV` reportou 12,6 V em 71 ms (prazo de 2 s). Cada resposta terminou em `>`. A tensão é fornecida pelo adaptador e a rodada usou apenas comandos locais do ELM.

**Tentativa de conexão pelo perfil do motor.** No MultiECUScan 5.5E FREE, com o ELM327 USB conectado ao Windows 11 e ao Palio, foi tentado `Connect` em Palio Restyling ’01 1.6 16V → Engine management → IAW 49F, usando `COM7` e a configuração anterior de 38.400 baud. A tela exibiu `CONNECTION FAILED` e `Suitable interface not found!`, sem apresentar identificação da ECU ou tempo limite. O procedimento orientava chave em MAR com motor desligado. A captura confirma a mensagem do programa, mas não confirma a posição da chave.

**Reabertura da serial no Windows 11.** Em `COM7`, a 38.400 baud, foram feitas três aberturas, com espera de 250, 1.500 e 250 ms antes do primeiro `ATI`. Foram enviados dois `ATI` em cada abertura, com prazo de 2 s por comando. Nenhuma das seis tentativas retornou bytes. A porta abriu nas três rodadas. A chave desligada foi solicitada, sem nova verificação física da chave e do conector OBD. O teste consultou apenas o adaptador.

**Python no Windows 11.** Com Python 3.13.1, pySerial 3.5 e o driver nativo do Windows, foram feitas três aberturas de `COM7` a 38.400 baud, 8N1, sem controle de fluxo, com RTS desligado e DTR desligado, ligado e desligado, respectivamente. Após 250 ms e limpeza do buffer de entrada, foram enviados dois `ATI` terminados em CR por abertura, com prazo de 2 s por comando. Os seis retornaram `ELM327 v2.1` e `>` em 20–70 ms. A rodada executou somente `ATI`; posição da chave e conexão OBD não foram verificadas fisicamente. O resultado demonstra comunicação local via pySerial, com a causa da intermitência ainda em aberto.

## Particularidades e próximos passos

O novo roteiro passou em quatro simulações (identificação KWP, recusa da ECU, PIDs OBD e ausência de resposta válida). O ponto de entrada real identificou o adaptador em Windows por `--so-usb` na COM7 a 38.400 baud, com resposta a `ATI` em 0,04 s.

1. **Identificação da ECU pendente.** A espera em STOP foi testada sem mudar o resultado. O proprietário confirmou o comportamento da luz de injeção em MAR e após a partida. Ainda falta confirmar o endereço e o serviço de identificação da variante 49FB.T1.
2. **Comparação.** Se houver acesso a uma interface K-line de funcionamento comprovado, comparar no mesmo perfil. Se houver resposta da ECU, usar a identificação como referência para o Python e validar a temperatura e a rotação com o motor desligado. As evidências atuais não localizam a causa na ECU, no chicote ou no scanner.
3. **macOS Apple Silicon.** Python 3.11.5 foi usado no Terminal. O scanner apareceu como `/dev/cu.usbmodem*`. A numeração muda com reconexões. O Terminal conseguiu acesso e a execução via sandbox do Codex encontrou permissão negada ao abrir a porta. Prefira o Terminal para ensaio físico.
4. **Portabilidade do Python.** O teste_garagem.py usa pySerial no Windows e o transporte POSIX no Mac. O protótipo obd_usb.py continua específico do Mac. A validação física do novo roteiro no Palio segue pendente.
5. **Segurança.** Manter a comunicação limitada à identificação e leitura, seguir as orientações de chave e estacionamento do AGENTS.md e resumir cada rodada sem identificadores pessoais.

## Referências para retomar

- [Apostila técnica da injeção 49FB para o motor Torque 1.6 16V (2002)](https://pdfcoffee.com/apostila-palio16-16v-49fb-pdf-free.html)
- [Catálogo de informações técnicas Mahle (aplicações Palio)](https://www.mahle-aftermarket.com/media/local-media-latin-america/catalogs/brasil/pdf-catalogos/catalogo_informacoes_tecnicas_mahle_2022.pdf#page=21)
- [Aplicação Alfatest para o Palio Weekend 1.6 16V](https://alfatest.com.br/tabela_aplicacao/index.php?ass=810&sis=42&veic=PALIO+WEEKEND+1.6+16V)
- [Veículos e interfaces suportados pelo MultiECUScan](https://www.multiecuscan.net/SupportedVehiclesList.aspx)
- [Instalação e uso do MultiECUScan no Windows](https://www.multiecuscan.net/HowToUse.aspx)
- [Comandos e protocolos do adaptador ELM327](https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf)

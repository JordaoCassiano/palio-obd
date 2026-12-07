#!/usr/bin/env python3
"""Teste offline do scanner do Palio Weekend 2002 1.6 16V Torque."""

import argparse
from contextlib import contextmanager
from datetime import datetime
import glob
import logging
import os
from pathlib import Path
import platform
import re
import select
import time
if os.name != "nt":
    import termios
    import tty


LOG = logging.getLogger("garagem")
BAUD_RATES = (38400, 115200, 9600, 19200, 57600)
IDENTITY = re.compile(r"ELM327|ELM-USB|OBDLINK|STN\d", re.I)


@contextmanager
def serial_port(path, baud):
    if os.name == "nt":
        import serial
        with serial.Serial(baudrate=baud, timeout=0.1, write_timeout=1) as port:
            port.port = path
            port.dtr = port.rts = False
            port.open()
            time.sleep(0.25)
            port.reset_input_buffer()
            yield port
        return
    with open(path, "r+b", buffering=0) as serial:
        fd = serial.fileno()
        original = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            settings = termios.tcgetattr(fd)
            settings[2] &= ~(termios.CSTOPB | getattr(termios, "CRTSCTS", 0))
            settings[2] |= termios.CLOCAL | termios.CREAD
            settings[4:6] = [baud, baud]
            termios.tcsetattr(fd, termios.TCSANOW, settings)
            termios.tcflush(fd, termios.TCIFLUSH)
            yield fd
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, original)


def request(fd, command, timeout=3):
    LOG.info("TX %s (prazo %gs)", command, timeout)
    payload = (command + "\r").encode("ascii")
    windows = os.name == "nt"
    written = fd.write(payload) if windows else os.write(fd, payload)
    if written != len(payload):
        raise OSError("Envio serial incompleto")

    raw = bytearray()
    started = time.monotonic()
    deadline = started + timeout
    try:
        while len(raw) < 8192:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"Sem prompt '>' após {command}")
            if windows:
                chunk = fd.read(min(256, fd.in_waiting or 1))
                if not chunk:
                    continue
            else:
                if not select.select([fd], [], [], remaining)[0]:
                    raise TimeoutError(f"Sem prompt '>' após {command}")
                chunk = os.read(fd, 256)
            if not chunk:
                raise OSError("Porta serial desconectada")
            raw.extend(chunk)
            if b">" in raw:
                reply = raw.split(b">", 1)[0].decode("ascii", errors="replace")
                return [line.strip() for line in reply.splitlines()
                        if line.strip() and line.strip().upper() != command]
        raise ValueError("Resposta serial excedeu o limite de 8192 bytes")
    finally:
        LOG.info("RX após %.2fs %r", time.monotonic() - started, bytes(raw))


def identify(path, rates):
    for baud in rates:
        LOG.info("Identificando adaptador em %s a %d baud", path, baud)
        with serial_port(path, baud) as fd:
            try:
                reply = request(fd, "ATI", timeout=2)
            except TimeoutError:
                continue
        if IDENTITY.search(" ".join(reply)):
            return baud
    return None


def payloads(reply, pid, size):
    prefix = f"41{pid:02X}"
    for line in reply:
        compact = "".join(line.split()).upper()
        if re.fullmatch(prefix + f"[0-9A-F]{{{2 * size}}}", compact):
            yield bytes.fromhex(compact[len(prefix):])


def read_vehicle(fd):
    for command in ("ATH0", "ATTP0"):
        if "OK" not in request(fd, command):
            raise ValueError(f"O adaptador não aceitou {command}")

    reply = request(fd, "0100", timeout=30)
    masks = [int.from_bytes(data, "big") for data in payloads(reply, 0, 4)]
    request(fd, "ATDP")
    if not masks:
        LOG.warning("Sem resposta OBD genérica válida a 0100. "
                    "Isso não determina a compatibilidade com a injeção Fiat.")
        return 1

    return read_supported_signals(fd, masks)


def read_supported_signals(fd, masks):
    LOG.info("Máscaras dos PIDs de 01 a 20 (hex): %s",
             ", ".join(f"{mask:08X}" for mask in masks))
    for pid, size, label in ((0x05, 1, "Temperatura do líquido de arrefecimento"),
                             (0x0C, 2, "Rotação")):
        if not any(mask & (1 << (32 - pid)) for mask in masks):
            LOG.info("%s: PID %02X não anunciado", label, pid)
            continue
        try:
            values = list(payloads(request(fd, f"01{pid:02X}"), pid, size))
        except TimeoutError as error:
            LOG.warning("%s", error)
            continue
        if not values:
            LOG.warning("%s: sem valor decodificável", label)
        for data in values:
            value = f"{data[0] - 40} °C" if pid == 0x05 else f"{int.from_bytes(data, 'big') / 4:g} rpm"
            LOG.info("%s: %s", label, value)
    return 0


def identify_ecu_kwp(fd):
    LOG.info("Teste experimental KWP2000 na K-line, endereço da central 0x10")
    for protocol, label in ((5, "rápida"), (4, "lenta")):
        LOG.info("Tentativa de inicialização %s", label)
        commands = ["ATPC", "ATM0", f"ATTP{protocol}", "ATH0", "ATAL", "ATSH8110F1"]
        if protocol == 4:
            commands.append("ATIIA10")
        for command in commands:
            if "OK" not in request(fd, command):
                raise ValueError(f"O scanner não aceitou {command}")

        # ReadECUIdentification. O ELM faz a inicialização antes da consulta.
        reply = request(fd, "1A80", timeout=12)
        compact = ["".join(line.split()).upper() for line in reply]
        if any(re.fullmatch(r"5A80(?:[0-9A-F]{2})+", line) for line in compact):
            LOG.info("A central respondeu à consulta de identificação 1A80.")
            request(fd, "ATPC")
            return 0
        if any(re.fullmatch(r"7F1A[0-9A-F]{2}", line) for line in compact):
            LOG.warning("A central respondeu, mas recusou a consulta 1A80. Veja o código no RX.")
            request(fd, "ATPC")
            return 2

    request(fd, "ATPC")
    LOG.warning("Sem resposta de identificação nas duas configurações KWP testadas.")
    return 1


def probe_kline(fd):
    voltage = request(fd, "ATRV")
    LOG.info("Tensão reportada pelo scanner: %s", " / ".join(voltage) or "(vazia)")
    for header, label in (("8110F1", "físico 0x10"), ("C133F1", "funcional 0x33")):
        LOG.info("Inicialização rápida explícita, endereçamento %s", label)
        for command in ("ATPC", "ATM0", "ATTP5", "ATH0", "ATAL", f"ATSH{header}"):
            if "OK" not in request(fd, command):
                raise ValueError(f"O scanner não aceitou {command}")
        reply = request(fd, "ATFI", timeout=8)
        if "?" in reply:
            LOG.warning("O scanner rejeitou ATFI no protocolo 5.")
            break
        if "OK" in reply:
            LOG.info("O scanner reportou inicialização bem-sucedida. Consultando identificação.")
            if header != "8110F1" and "OK" not in request(fd, "ATSH8110F1"):
                raise ValueError("O scanner recusou o cabeçalho da consulta física")
            reply = request(fd, "1A80", timeout=8)
            request(fd, "ATPC")
            if any(re.fullmatch(r"5A80(?:[0-9A-F]{2})+|7F1A[0-9A-F]{2}",
                                "".join(line.split()).upper()) for line in reply):
                LOG.info("Resposta da central à consulta 1A80 registrada no RX.")
                return 0
            LOG.warning("Inicialização reportada como OK, sem resposta identificável a 1A80.")
            return 1
    request(fd, "ATPC")
    LOG.warning("Nenhuma tentativa explícita de inicialização foi confirmada.")
    return 1


def test_legacy_protocols(fd):
    """Testa perfis fixos e distingue resposta OBD de inicialização elétrica."""
    request(fd, "ATRV")
    # ATD limpa cabeçalhos/endereço herdados das tentativas anteriores.
    # M0 impede que uma seleção de protocolo bem-sucedida seja memorizada.
    for cmd in ("ATD", "ATM0", "ATH0"):
        if "OK" not in request(fd, cmd):
            raise ValueError(f"Configuração inicial recusada pelo scanner: {cmd}")

    profiles = (
        ("ISO 9141-2, inicialização a 5 baud", "ATTP3"),
        ("KWP2000, inicialização a 5 baud", "ATTP4"),
        ("KWP2000, inicialização rápida implícita", "ATTP5"),
    )
    try:
        for name, protocol in profiles:
            LOG.info("Perfil OBD funcional: %s", name)
            if "OK" not in request(fd, "ATPC"):
                raise ValueError("O ELM não confirmou o encerramento do protocolo")
            time.sleep(2.6)
            if "OK" not in request(fd, protocol):
                LOG.warning("Seleção recusada pelo ELM: %s", name)
                continue
            reply = request(fd, "0100", timeout=12)
            masks = [int.from_bytes(data, "big") for data in payloads(reply, 0, 4)]
            if masks:
                LOG.info("Resposta OBD válida no perfil %s", name)
                return read_supported_signals(fd, masks)
            if any(re.fullmatch(r"7F01[0-9A-F]{2}", "".join(line.split()).upper())
                   for line in reply):
                LOG.info("Um módulo respondeu ao serviço 01 com recusa. Veja RX.")
                return 2
            LOG.info("Perfil %s sem resposta OBD reconhecida: %s", name, " / ".join(reply))

        # Hipótese para o endereço do motor: tenta apenas a negociação lenta.
        # Não envia solicitações OBD se as palavras-chave forem proprietárias.
        LOG.info("ISO 9141, negociação lenta experimental no endereço 0x10")
        for cmd in ("ATPC", "ATTP3", "ATIIA10", "ATKW0"):
            if "OK" not in request(fd, cmd):
                LOG.warning("Etapa indisponível no adaptador: %s", cmd)
                return 1
        time.sleep(2.6)
        reply = request(fd, "ATSI", timeout=12)
        if any(re.search(r"\bOK$", line.upper()) for line in reply):
            LOG.info("ELM reportou inicialização lenta. Consultando palavras-chave.")
            request(fd, "ATKW")
        else:
            LOG.info("Inicialização lenta sem confirmação: %s", " / ".join(reply))
        LOG.info("Sem leitura de sinais nesta rodada. Consulte o log de cada perfil.")
        return 1
    finally:
        # Alterações temporárias do ELM; deixa o próximo teste com os padrões.
        try:
            for cmd in ("ATPC", "ATD"):
                if "OK" not in request(fd, cmd):
                    LOG.warning("Adaptador não confirmou %s na saída", cmd)
        except (OSError, ValueError) as error:
            LOG.warning("Falha ao restaurar os padrões do adaptador: %s", error)


def roteiro(fd):
    LOG.info("MAR confirmado. Alvo: motor Torque 1.6 16V, família IAW 49F.")
    LOG.info("Perfil KWP de identificação. Endereço 0x10 e serviço 1A80 experimentais.")
    try:
        result = identify_ecu_kwp(fd)
    except ValueError as error:
        LOG.warning("Configuração KWP interrompida: %s", error)
    else:
        if result in (0, 2):
            return result

    LOG.info("Testando se o motor anuncia PIDs OBD em um dos perfis fixos da K-line.")
    for name, protocol in (("ISO 9141 lento", 3), ("KWP lento", 4), ("KWP rápido", 5)):
        LOG.info("Perfil %s", name)
        for command in ("ATPC", "ATD", "ATM0", "ATH0", f"ATTP{protocol}"):
            if "OK" not in request(fd, command):
                LOG.warning("ELM recusou configuração %s. Perfil ignorado.", command)
                break
        else:
            time.sleep(2.6)
            reply = request(fd, "0100", timeout=12)
            masks = [int.from_bytes(data, "big") for data in payloads(reply, 0, 4)]
            if masks:
                LOG.info("Resposta OBD válida no perfil %s.", name)
                return read_supported_signals(fd, masks)
            if any(re.fullmatch(r"7F01[0-9A-F]{2}", "".join(line.split()).upper())
                   for line in reply):
                LOG.warning("Resposta negativa do módulo ao serviço 01.")
                return 2
    LOG.warning("Nenhuma resposta de ECU reconhecida nos perfis testados.")
    return 1


def confirm(prompt):
    return input(prompt + " [s/N] ").strip().casefold() in ("s", "sim")


def log_voltage(fd, stage):
    reply = request(fd, "ATRV", timeout=2)
    voltage = next((line for line in reply if re.fullmatch(r"\d+(?:[.,]\d+)?\s*V", line, re.I)), None)
    if voltage:
        LOG.info("%s | tensão informada pelo adaptador: %s", stage, voltage)
    else:
        LOG.warning("%s | sem leitura de tensão: %r", stage, reply)


def run(args):
    LOG.info("Veículo: Fiat Palio Weekend 2002 1.6 16V Torque")
    LOG.info("Sistema: %s %s / Python %s", platform.system(), platform.machine(),
             platform.python_version())
    if os.name == "nt":
        from serial.tools.list_ports import comports
        candidates = sorted(p.device for p in comports() if p.vid is not None)
        ports = candidates
    else:
        ports = sorted(glob.glob("/dev/cu.*"))
        candidates = [path for path in ports if path.startswith(
            ("/dev/cu.usbmodem", "/dev/cu.usbserial", "/dev/cu.wchusbserial", "/dev/cu.SLAB_USBtoUART"))]
    LOG.info("Portas detectadas: %s", ", ".join(ports) or "(nenhuma)")
    if not args.porta and len(candidates) != 1:
        LOG.warning("Conecte apenas o scanner USB ou indique a porta com --porta.")
        return 1

    path = args.porta or candidates[0]
    if path not in ports:
        LOG.error("Porta selecionada ausente: %s", path)
        return 1
    rates = (args.baud,) if args.baud else BAUD_RATES
    if args.so_usb:
        LOG.info("Etapa USB somente. O carro pode ficar desconectado.")
        baud = identify(path, rates)
        if baud is not None:
            LOG.info("Adaptador identificado a %d baud", baud)
            return 0
        LOG.warning("Nenhuma identificação compatível com a rotina ELM327.")
        return 1

    if not confirm("Carro estacionado, freio de mão acionado, chave desligada "
                   "e scanner encaixado no conector de diagnóstico correto?"):
        LOG.info("Etapa no carro cancelada antes de enviar comandos")
        return 1

    vehicle_test = read_vehicle
    if args.fiat_kline:
        vehicle_test = identify_ecu_kwp
    if args.legado:
        vehicle_test = test_legacy_protocols
    if args.sonda_kline:
        vehicle_test = probe_kline
    if args.roteiro:
        vehicle_test = roteiro

    # Testa primeiro a taxa já observada a fim de manter a mesma sessão até MAR.
    baud = rates[0]
    LOG.info("Etapa com chave desligada. Abrindo %s a %d baud", path, baud)
    with serial_port(path, baud) as fd:
        try:
            identified = bool(IDENTITY.search(" ".join(request(fd, "ATI"))))
        except TimeoutError:
            identified = False
        if args.roteiro and not identified:
            LOG.info("Repetindo ATI na mesma porta com a chave desligada.")
            try:
                identified = bool(IDENTITY.search(" ".join(request(fd, "ATI", 2))))
            except TimeoutError:
                pass
            if not identified:
                LOG.warning("ELM sem identificação. Confira o USB antes de tentar MAR.")
                return 1
        if args.roteiro:
            LOG.info("Mantenha a chave em STOP por 60 s. Aguarde o pedido de MAR.")
            for elapsed in (0, 30, 60):
                if elapsed:
                    time.sleep(30)
                log_voltage(fd, f"STOP +{elapsed}s")
            print("Ao virar a chave, observe se a luz de injeção acende.")
        if not confirm("Vire a chave até MAR, sem dar partida. Painel aceso e motor desligado?"):
            LOG.info("Etapa com ignição ligada cancelada")
            return 1
        LOG.info("Etapa com ignição ligada. Mesma porta serial, sem reabrir.")
        if args.roteiro:
            log_voltage(fd, "MAR confirmado")
            result = vehicle_test(fd)
            print("Desligue a chave agora.")
            lamp = input("A luz de injeção acendeu ao entrar em MAR? [s/n/Enter se não observou] ").strip().casefold()
            LOG.info("Luz de injeção em MAR (relato): %s",
                     {"s": "acendeu", "n": "não acendeu"}.get(lamp, "sem confirmação"))
            return result
        if not identified:
            try:
                identified = bool(IDENTITY.search(" ".join(request(fd, "ATI"))))
            except TimeoutError:
                pass
        if identified:
            return vehicle_test(fd)

    for baud in rates[1:]:
        LOG.info("Tentando %d baud com ignição ligada", baud)
        with serial_port(path, baud) as fd:
            try:
                identified = bool(IDENTITY.search(" ".join(request(fd, "ATI"))))
            except TimeoutError:
                continue
            if identified:
                return vehicle_test(fd)

    LOG.warning("Nenhuma identificação compatível com a rotina ELM327. "
                "Anote o modelo do scanner e se algum LED acendeu.")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--roteiro", action="store_true", help="identificação KWP e perfis OBD da K-line")
    mode.add_argument("--legado", action="store_true",
                      help="compara ISO 9141-2 e KWP2000 pela K-line")
    mode.add_argument("--fiat-kline", action="store_true",
                      help="tenta identificar a central com uma consulta experimental KWP2000")
    mode.add_argument("--sonda-kline", action="store_true",
                      help="registra a tensão e testa a inicialização rápida explícita")
    mode.add_argument("--so-usb", action="store_true",
                      help="identifica o scanner com ATI sem fazer consultas ao carro")
    parser.add_argument("--porta", help="porta do scanner, por exemplo COM7 ou /dev/cu.usbmodem12401")
    parser.add_argument("--baud", type=int, choices=BAUD_RATES, help="testa apenas a taxa informada")
    args = parser.parse_args()
    port_pattern = r"COM[1-9]\d*" if os.name == "nt" else r"/dev/cu\.[^/]+"
    if args.porta and not re.fullmatch(port_pattern, args.porta):
        parser.error("formato de porta inválido")

    name = f"garagem_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.log"
    log_path = Path(__file__).resolve().with_name(name)
    try:
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
    except OSError as error:
        parser.exit(1, f"Não foi possível criar o log ao lado do script: {error}\n")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[file_handler, logging.StreamHandler()])
    LOG.info("Log: %s", log_path)
    try:
        return run(args)
    except PermissionError as error:
        LOG.error("Acesso à porta bloqueado: %s. Feche outros programas usando o scanner.", error)
        return 1
    except (OSError, ValueError, EOFError, ImportError) as error:
        LOG.error("Teste interrompido: %s", error)
        return 1
    except KeyboardInterrupt:
        LOG.info("Teste cancelado com Control+C")
        return 130
    finally:
        if not args.so_usb:
            LOG.info("Desligue a chave antes de retirar o scanner.")
        LOG.info("Log salvo em %s", log_path)


if __name__ == "__main__":
    raise SystemExit(main())

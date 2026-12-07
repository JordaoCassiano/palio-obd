#!/usr/bin/env python3
"""Identifica um adaptador serial ELM327 e consulta os PIDs OBD-II básicos."""

import argparse
import glob
import os
import re
import select
import termios
import time
import tty


def exchange(port, command, timeout):
    request = (command + "\r").encode("ascii")
    if os.write(port, request) != len(request):
        raise OSError("Envio serial incompleto")
    deadline = time.monotonic() + timeout
    response = bytearray()
    while select.select([port], [], [], max(0, deadline - time.monotonic()))[0]:
        chunk = os.read(port, 256)
        if not chunk:
            raise OSError("A porta serial foi desconectada")
        response.extend(chunk)
        if b">" in response:
            payload = response.split(b">", 1)[0].decode("ascii", errors="replace")
            return [line.strip() for line in payload.splitlines()
                    if line.strip() and line.strip().upper() != command]
        if time.monotonic() >= deadline:
            break
    raise TimeoutError(f"Sem resposta completa ao comando {command}")


def probe(path, baud, read_pids):
    with open(path, "r+b", buffering=0) as serial:
        port = serial.fileno()
        original = termios.tcgetattr(port)
        try:
            tty.setraw(port)
            settings = termios.tcgetattr(port)
            settings[4:6] = [baud, baud]
            settings[2] &= ~getattr(termios, "CRTSCTS", 0)
            termios.tcsetattr(port, termios.TCSANOW, settings)
            termios.tcflush(port, termios.TCIFLUSH)
            identity = exchange(port, "ATI", 3)
            print("Identificação do adaptador:", " / ".join(identity) or "(vazia)")
            if read_pids:
                if not re.search(r"ELM327|ELM-USB|OBDLINK|STN\d", " ".join(identity), re.I):
                    raise ValueError("Identificação ELM327 compatível não reconhecida")
                if "OK" not in exchange(port, "ATSP0", 3):
                    raise ValueError("O adaptador recusou a seleção automática de protocolo")
                response = exchange(port, "0100", 30)
                print("Resposta a 0100:", " / ".join(response) or "(vazia)")
                if not any(re.fullmatch(r"4100[0-9A-F]{8}", "".join(line.split()).upper())
                           for line in response):
                    raise ValueError("Nenhuma resposta padrão de PIDs recebida")
        finally:
            termios.tcsetattr(port, termios.TCSANOW, original)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("porta", nargs="?", help="Porta serial, por exemplo /dev/cu.usbserial-123")
    parser.add_argument("--baud", type=int, default=38400,
                        choices=(9600, 19200, 38400, 57600, 115200))
    parser.add_argument("--pids", action="store_true", help="Solicita ao carro os PIDs básicos")
    args = parser.parse_args()

    if args.porta is None:
        print("Portas seriais disponíveis:")
        for path in sorted(glob.glob("/dev/cu.*")):
            print(path)
        return 0

    if not re.fullmatch(r"/dev/cu\.[^/]+", args.porta):
        parser.error("informe uma porta serial /dev/cu.* do macOS")
    try:
        probe(args.porta, args.baud, args.pids)
    except (OSError, ValueError, termios.error) as error:
        parser.exit(1, f"Falha: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

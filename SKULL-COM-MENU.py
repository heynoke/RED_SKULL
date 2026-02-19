#!/usr/bin/env python3
# skull.py
# Requisitos: pip install opencv-python numpy
# Coloque o vídeo:
# vecteezy_3d-rendered-human-skull-spinning-with-red-horror-effects-on_56629576.mp4
# na mesma pasta deste script.

import cv2
import numpy as np
import time
import sys
import os
import signal
import threading

# --------------------- CONFIGURAÇÃO (MODIFIQUE AQUI) ---------------------
VIDEO_PATH = "vecteezy_3d-rendered-human-skull-spinning-with-red-horror-effects-on_56629576.mp4"

# Detalhe: quanto maior WIDTH, mais detalhe e mais custo CPU/GPU
WIDTH = 120   # -----> aumentar para MAIS DETALHE (ex: 140), diminuir para MAIS PERFORMANCE (ex: 60)

# Presets de caracteres (do mais "sólido"/escuro para o mais claro)
CHARSET_PRESETS = {
    "simple": "@%#*+=-:. ",
    "detailed": "@$B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\\|()1{}[]?-_+~<>i!lI;:,\"^`'. ",
    "classic": "@%#*+=-:. ",
    "blocks": "█▓▒░ ",
}
# Escolha qual preset usar por padrão:
CHARSET = CHARSET_PRESETS["detailed"]

# Como colorir:
# 'truecolor' -> usa cor original do vídeo (24-bit)
# 'red_only'  -> força só canal vermelho (estilo horror)
# 'grayscale' -> sem cor (mais rápido)
# 'none'      -> sem cor ASCII simples (mais rápido ainda)
COLOR_MODE = "truecolor"  # mudar aqui se quiser economia de CPU

MIN_HEIGHT = 1
# -------------------------------------------------------------------------

# ========================= VELOCIDADE (MUITO ÓBVIO) =========================
# Você pode MUDAR AQUI diretamente no código:
#
#   SPEED = 1.0    -> velocidade NORMAL
#   SPEED = 2.0    -> duas vezes mais rápido
#   SPEED = 3.5    -> 3.5x mais rápido
#
# Em tempo de execução também é possível aumentar/diminuir usando:
#    +  -> aumenta velocidade
#    -  -> diminui velocidade
#    c  -> troca CHARSET preset
#    v  -> troca COLOR_MODE
#    q  -> sair
#
# **Mude este valor inicial abaixo**:
SPEED = 2.5   # <<<======== MUDAR AQUI PARA AUMENTAR/REDUZIR A VELOCIDADE ==========
# ============================================================================

# threadsafe globals
_running = True
_lock = threading.Lock()

# handler Ctrl+C
def _cleanup_and_exit(cap=None, signum=None, frame=None):
    global _running
    _running = False
    try:
        if cap is not None:
            cap.release()
    except:
        pass
    sys.stdout.write("\033[?25h")  # mostrar cursor
    sys.stdout.write("\n")
    sys.stdout.flush()
    if signum is not None:
        sys.exit(0)

signal.signal(signal.SIGINT, _cleanup_and_exit)


def pixel_to_index(gray, charset):
    return int(gray * (len(charset) - 1) / 255)


def frame_to_ascii_lines(frame, width, max_rows, charset, color_mode):
    """
    Converte frame BGR para linhas ASCII (com cor se solicitado).
    Produz lista de strings (cada string = uma linha pronta para imprimir).
    """
    h, w, _ = frame.shape
    aspect = h / float(w)
    new_h = int(aspect * width * 0.55)
    new_h = max(MIN_HEIGHT, new_h)
    if max_rows and max_rows > 0:
        new_h = min(new_h, max_rows - 1)

    small = cv2.resize(frame, (width, new_h), interpolation=cv2.INTER_AREA)
    bgr = small.astype(np.uint8)

    if color_mode == "grayscale" or color_mode == "none":
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    else:
        # calcula brilho para mapear chars
        gray = (0.299 * bgr[..., 2] + 0.587 * bgr[..., 1] + 0.114 * bgr[..., 0]).astype(np.uint8)

    lines = []
    for row_idx in range(new_h):
        row_bgr = bgr[row_idx]
        row_gray = gray[row_idx]
        parts = []
        if color_mode in ("truecolor", "red_only"):
            # cor por caractere (pesado)
            for col in range(width):
                r = int(row_bgr[col, 2])
                g = int(row_bgr[col, 1])
                b = int(row_bgr[col, 0])
                if color_mode == "red_only":
                    g = 0
                    b = 0
                ch = charset[pixel_to_index(row_gray[col], charset)]
                parts.append(f"\033[38;2;{r};{g};{b}m{ch}")
            line = "".join(parts) + "\033[0m"
        elif color_mode == "grayscale":
            # sem cor, mas usando densidade alta
            chars = [charset[pixel_to_index(v, charset)] for v in row_gray]
            line = "".join(chars)
        else:  # 'none'
            # sem cor, sem reset, mais rápido
            chars = [charset[pixel_to_index(v, charset)] for v in row_gray]
            line = "".join(chars)
        lines.append(line)
    return lines


def get_terminal_size():
    try:
        import shutil
        cols, rows = shutil.get_terminal_size(fallback=(160, 48))
        return cols, rows
    except:
        return 160, 48


# ---- thread que escuta teclas para ajustar SPEED e presets em tempo real ----
def input_listener():
    """
    Escuta teclas:
      + / =   : aumenta SPEED
      -       : diminui SPEED
      c       : troca charset preset
      v       : troca color mode
      q       : sai
    """
    global SPEED, CHARSET, COLOR_MODE, _running
    # Windows
    if os.name == "nt":
        import msvcrt
        while _running:
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in ("+", "="):
                    with _lock:
                        SPEED = min(12.0, SPEED + 0.5)
                elif ch == "-":
                    with _lock:
                        SPEED = max(0.25, SPEED - 0.5)
                elif ch.lower() == "q":
                    _running = False
                    break
                elif ch.lower() == "c":
                    # cycle charset
                    keys = list(CHARSET_PRESETS.keys())
                    idx = keys.index(next(k for k, v in CHARSET_PRESETS.items() if v == CHARSET))
                    CHARSET = CHARSET_PRESETS[keys[(idx + 1) % len(keys)]]
                elif ch.lower() == "v":
                    # cycle color mode
                    modes = ["truecolor", "red_only", "grayscale", "none"]
                    idx = modes.index(COLOR_MODE)
                    COLOR_MODE = modes[(idx + 1) % len(modes)]
            else:
                time.sleep(0.05)
    else:
        # Unix-like
        import sys, tty, termios, select
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            while _running:
                dr, dw, de = select.select([sys.stdin], [], [], 0.05)
                if dr:
                    ch = sys.stdin.read(1)
                    if ch in ("+", "="):
                        with _lock:
                            SPEED = min(12.0, SPEED + 0.5)
                    elif ch == "-":
                        with _lock:
                            SPEED = max(0.25, SPEED - 0.5)
                    elif ch.lower() == "q":
                        _running = False
                        break
                    elif ch.lower() == "c":
                        keys = list(CHARSET_PRESETS.keys())
                        idx = keys.index(next(k for k, v in CHARSET_PRESETS.items() if v == CHARSET))
                        CHARSET = CHARSET_PRESETS[keys[(idx + 1) % len(keys)]]
                    elif ch.lower() == "v":
                        modes = ["truecolor", "red_only", "grayscale", "none"]
                        idx = modes.index(COLOR_MODE)
                        COLOR_MODE = modes[(idx + 1) % len(modes)]
                else:
                    time.sleep(0.02)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)


def main():
    global _running, SPEED, CHARSET, COLOR_MODE

    if not os.path.exists(VIDEO_PATH):
        print(f"Vídeo não encontrado: {VIDEO_PATH}")
        return

    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        print("Erro ao abrir vídeo.")
        return

    # registra cleanup que conhece cap
    def _sig_cleanup(signum=None, frame=None):
        _cleanup_and_exit(cap, signum, frame)
    signal.signal(signal.SIGINT, _sig_cleanup)

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    # iniciar listener de teclado em thread
    t = threading.Thread(target=input_listener, daemon=True)
    t.start()

    cols, rows = get_terminal_size()
    width = min(WIDTH, max(10, cols - 2))

    # mensagem de instruções
    instructions = (
        "SKULL ASCII - CONTROLES: [+] aumentar velocidade  [-] diminuir  [c] trocar charset  [v] trocar color mode  [q] sair\n"
        "Atualmente: charset='{}'  color_mode='{}'  WIDTH={}  (aperte +/- enquanto roda)\n"
        "OBS: Se o terminal piscar muito, reduza WIDTH ou troque COLOR_MODE para 'grayscale' ou 'none'.\n"
    ).format(next(k for k, v in CHARSET_PRESETS.items() if v == CHARSET), COLOR_MODE, WIDTH)

    # limpa tela e esconde cursor
    sys.stdout.write("\033[2J\033[H\033[?25l")
    sys.stdout.flush()

    # imprime instruções fixas no topo
    sys.stdout.write("\033[1;1H" + instructions + "\n")
    sys.stdout.flush()

    try:
        while _running:
            loop_start = time.perf_counter()

            # le o valor SPEED de forma thread-safe
            with _lock:
                local_speed = float(SPEED)

            # decidir quantos frames pular e ajuste de delay:
            # strategy: skip_frames = max(1, int(local_speed))
            # delay_scale = local_speed (quanto maior, menor o delay)
            skip_frames = max(1, int(local_speed))
            delay = 1.0 / (fps * max(0.05, local_speed))  # limite inferior pra evitar dividir por 0

            frame = None
            ret = False
            for _ in range(skip_frames):
                ret, frame = cap.read()
                if not ret:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = cap.read()
            if not ret or frame is None:
                # se algo deu errado, tenta reiniciar
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
                if not ret:
                    time.sleep(0.1)
                    continue

            # recalcula terminal se redimensionado
            cols, rows = get_terminal_size()
            width = min(WIDTH, max(10, cols - 2))

            ascii_lines = frame_to_ascii_lines(frame, width, rows, CHARSET, COLOR_MODE)

            # atualiza linha de status (velocidade / presets) na linha 1 (parte das instruções)
            status = f"SPEED={local_speed:.2f}  SKIP_FRAMES={skip_frames}  CHARSET={next(k for k,v in CHARSET_PRESETS.items() if v == CHARSET):10s}  COLOR_MODE={COLOR_MODE}"
            sys.stdout.write("\033[1;1H" + instructions.splitlines()[0] + "\n")
            sys.stdout.write("\033[2;1H" + status + "\033[K\n")  # \033[K limpa linha à direita

            # desenhar caveira (começando na linha 4 pra deixar espaço pras instruções)
            out = "\033[4;1H" + "\n".join(ascii_lines) + "\n"
            sys.stdout.write(out)
            sys.stdout.flush()

            elapsed = time.perf_counter() - loop_start
            to_sleep = delay - elapsed
            if to_sleep > 0:
                time.sleep(to_sleep)
            # loop continua
    except Exception as e:
        # em caso de erro, garante cleanup
        print("\nErro:", e)
    finally:
        _cleanup_and_exit(cap)


if __name__ == "__main__":
    main()

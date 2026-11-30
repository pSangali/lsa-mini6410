# -*- coding: utf-8 -*-
"""Tela inicial do LSA (Laboratorio de Sistemas Autonomos - PUCRS) para a Mini6410.

Tela 480x272 com toque. Roda em Python 2.7 + pygame 1.9.1 (placa) e Python 3 +
pygame 2 (PC, para testes). Nao abre os programas: escreve a acao escolhida no
arquivo passado como argumento e sai; o script /usr/local/bin/lsa executa a
acao e abre a tela de novo (assim o jogo tem toda a RAM e o framebuffer).
Antes de sair, grava a tela "Abrindo..." em /tmp/lsa-tela.raw (RGB565) para o
script mostrar enquanto o jogo carrega.

Acoes: doom, gb:<arquivo>, c2, terminal, desligar, reiniciar.
Controles: toque; teclado (setas, Enter, Esc, Home, 1-9); botoes da placa
(gpio-keys lidos direto de /dev/input/event0): K1-K4 setas, K5 ok, K6 voltar,
K7/K8 inicio. Dentro dos jogos, K7/K8 fecham o jogo (servico lsa-botoes).

Desempenho (ARM11 a 533 MHz): cada tela e montada uma vez e guardada; a cada
quadro so o radar e a faixa animada do topo sao atualizados.
"""
from __future__ import division, print_function, unicode_literals

import errno
import glob
import json
import math
import os
import random
import struct
import subprocess
import sys
import time

import pygame

W, H = 480, 272
FPS = 12
ROMS = os.environ.get("LSA_ROMS", "/root/roms")
RELOGIO_OK = 1500000000
FONTES = "/usr/share/fonts/truetype/freefont"
PASTA = os.environ.get("LSA_PASTA", "/usr/local/share/lsa")
LOGO = os.path.join(PASTA, "lsa-logo.png")            # logo do LSA, com transparencia
PUCRS = os.path.join(PASTA, "pucrs-logo.png")         # logo oficial da PUCRS sobre branco
PUCRS_PEQ = os.path.join(PASTA, "pucrs-logo-peq.png")
ABERTURA = os.path.join(PASTA, "lsa-abertura.png")    # logo completo 480x272
ABERTURA_SEG = 3.0
TELA_RAW = os.environ.get("LSA_TELA_RAW", "/tmp/lsa-tela.raw")
BOTOES_DEV = os.environ.get("LSA_BOTOES", "/dev/input/event0")
BOTOES_LOG = os.environ.get("LSA_BOTOES_LOG", "/var/log/lsa-botoes.log")
C2_ESTADO = os.environ.get("LSA_C2", "/root/.c2/estado.json")
# vitrine/protecao de tela: 0 = nunca (pedido do usuario: menu sempre na tela);
# para religar, exportar LSA_DESCANSO=150 no script /usr/local/bin/lsa
DESCANSO_SEG = int(os.environ.get("LSA_DESCANSO", "0"))

FUNDO = (10, 16, 30)
GRADE = (18, 29, 50)
CIANO = (70, 220, 255)
CIANO_ESC = (30, 110, 140)
LARANJA = (255, 150, 50)
VERDE = (90, 220, 120)
VERMELHO = (240, 80, 80)
AMARELO = (250, 205, 70)
ROXO = (170, 140, 255)
BRANCO = (235, 240, 248)
CINZA = (130, 145, 170)
BOTAO = (24, 38, 64)
BORDA = (46, 72, 110)
GRAD_CIMA = (34, 52, 86)
GRAD_BAIXO = (20, 31, 54)
GRAD_CIMA_ON = (56, 88, 138)
GRAD_BAIXO_ON = (36, 58, 96)
# faixa clara do topo (os logos oficiais sao feitos para fundo branco)
CAB = (255, 255, 255)
CAB_TXT = (16, 36, 64)
CAB_CINZA = (96, 108, 128)
AZUL_PUC = (0, 82, 140)
AZUL_PUC_CLARO = (0, 200, 240)
CAB_ALT = 76
CORPO_Y = CAB_ALT + 2

DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# codigos do gpio-keys da Mini6410 (linux/input.h) -> botoes K da placa
EV_KEY = 1
K_UP, K_DOWN, K_LEFT, K_RIGHT = 103, 108, 105, 106     # K1, K2, K3, K4
K_MENU, K_BACK, K_K7, K_HOME = 139, 158, 232, 102      # K5, K6, K7, K8

SOBRE_TXT = ["Núcleo multidisciplinar de robótica, inteligência artificial",
             "e sistemas embarcados, com projetos em parceria com a indústria."]
SOBRE_AREAS = [("drone", "Drones", "UAV"), ("barco", "Barcos", "USV"),
               ("rover", "Terrestres", "UGV"), ("humanoide", "Humanoides", "")]
# galeria "Robos do LSA": fotos do site do laboratorio recortadas em 480x194 (gera-galeria.py)
GALERIA_DIR = os.path.join(PASTA, "galeria")
GALERIA = [("1-drones.png", "Drones · UAV", "Veículos aéreos não tripulados"),
           ("2-barcos.png", "Barcos autônomos · USV", "Veículos de superfície não tripulados"),
           ("3-terrestres.png", "Veículos terrestres · UGV", "Robôs terrestres não tripulados"),
           ("4-humanoides.png", "Humanoides", "Robôs com forma humana"),
           ("5-laboratorio.png", "Laboratório", "Espaço e equipamentos do LSA")]
GALERIA_SEG = 6
VITRINE_FRASES = ["Oi! Eu sou o C-2!", "Sou o mascote do LSA!", "Toque na tela para começar",
                  "Laboratório de Sistemas Autônomos", "Bip-bup!", "Drones, barcos, humanoides...",
                  "Vem conhecer o LSA!"]

CLIMA_ARQ = os.environ.get("LSA_CLIMA", "/var/cache/lsa/clima.json")
DIAS_LONGOS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira",
               "sábado", "domingo"]
MESES_LONGOS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
                "setembro", "outubro", "novembro", "dezembro"]
TELA_CHEIA = ("galeria", "relogio")
WIFI_POR_PAG = 4                  # redes por pagina na tela Wi-Fi
FUTEBOL_ARQ = os.environ.get("LSA_FUTEBOL", "/var/cache/lsa/futebol.json")
ESCUDOS = os.path.join(os.path.dirname(FUTEBOL_ARQ), "escudos")
VELOCIDADE_ARQ = os.environ.get("LSA_VELOCIDADE", "/var/cache/lsa/velocidade.json")
COTACAO_ARQ = os.environ.get("LSA_COTACAO", "/var/cache/lsa/cotacao.json")
NOTICIAS_ARQ = os.environ.get("LSA_NOTICIAS", "/var/cache/lsa/noticias.json")
AVIOES_ARQ = os.environ.get("LSA_AVIOES", "/var/cache/lsa/avioes.json")
MAPA = os.path.join(PASTA, "mapa-mundo.png")           # 480x187, lat 82N..58S (gera_mapa.py)
MAPA_Y, MAPA_LAT_N, MAPA_LAT_S = 82, 82.0, -58.0
POA = (-51.23, -30.03)                                  # Porto Alegre (LSA)
F1_ARQ = os.environ.get("LSA_F1", "/var/cache/lsa/f1.json")
F1_VERMELHO = (225, 6, 0)
F1_CORES = {"mercedes": (0, 210, 190), "ferrari": (232, 0, 45), "red_bull": (54, 113, 198), "mclaren": (255, 128, 0),
            "rb": (102, 146, 255), "alpine": (0, 147, 204), "haas": (215, 215, 222), "audi": (150, 156, 170),
            "williams": (100, 196, 255), "aston_martin": (34, 153, 113), "cadillac": (220, 190, 110)}
ONIBUS_ARQ = os.environ.get("LSA_ONIBUS", "/var/cache/lsa/onibus.json")
ONIBUS_FAVORITOS = ("T1", "T13")        # as linhas que o usuario mais pega: sempre em destaque
FERIADOS = {(1, 1), (2, 2), (21, 4), (1, 5), (7, 9), (20, 9), (12, 10), (2, 11), (15, 11), (20, 11), (25, 12)}
AVISO_ARQ = os.environ.get("LSA_AVISO", "/tmp/lsa-aviso.json")   # gravado por aviso.py (gol etc.)
AVISO_SEG = 5.5
AVIOES_PERTO_ARQ = os.environ.get("LSA_AVIOES_PERTO", "/var/cache/lsa/avioes-perto.json")
PERTO_ATIVO = "/tmp/lsa-avioes-perto-ativo"             # avisa o servico para consultar a cada 15 s
MAPA_RS = os.path.join(PASTA, "mapa-rs.png")           # 250x190 (gera_mapa_rs.py: mesmos limites)
RS_LON_O, RS_LON_L, RS_LAT_N, RS_LAT_S = -56.0, -46.0, -26.296, -32.904
CIDADES = [("Caxias do Sul", -51.18, -29.17), ("Pelotas", -52.34, -31.77), ("Santa Maria", -53.81, -29.69),
           ("Florianópolis", -48.55, -27.59)]
GREMIO_AZUL, INTER_VERMELHO = (0, 150, 220), (225, 50, 50)


def clima_txt(codigo, dia=True):
    """Codigo WMO da Open-Meteo -> (texto, icone)."""
    c = int(codigo)
    if c == 0:
        return "Céu limpo", "sol" if dia else "lua"
    if c in (1, 2):
        return ("Poucas nuvens" if c == 1 else "Parcialmente nublado"), "sol_nuvem" if dia else "lua_nuvem"
    if c == 3:
        return "Nublado", "nuvem"
    if c in (45, 48):
        return "Neblina", "neblina"
    if 51 <= c <= 57:
        return "Garoa", "garoa"
    if 61 <= c <= 67 or 80 <= c <= 82:
        return ("Chuva" if c < 80 else "Pancadas de chuva"), "chuva"
    if 71 <= c <= 77 or c in (85, 86):
        return "Neve", "neve"
    if c >= 95:
        return "Tempestade", "tempestade"
    return "—", "nuvem"


def le_clima():
    try:
        with open(CLIMA_ARQ) as f:
            return json.load(f)
    except (IOError, OSError, ValueError):
        return None


SOBRE_CONTATO = ["Escola Politécnica · Av. Ipiranga, 6681 · Sala 32/725 · Porto Alegre",
                 "(51) 3353-8700 · github.com/lsa-pucrs · mais de 15 anos de pesquisa"]


def fonte(tam, negrito=False):
    arq = os.path.join(FONTES, "FreeSansBold.ttf" if negrito else "FreeSans.ttf")
    if os.path.exists(arq):
        return pygame.font.Font(arq, tam)
    return pygame.font.Font(None, int(tam * 1.35))


def imagem(arq, alfa=False):
    try:
        img = pygame.image.load(arq)
        return img.convert_alpha() if alfa else img.convert()
    except (pygame.error, IOError, OSError):
        return None


def mistura(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def suave(t):
    """Ease-out cubico para as transicoes."""
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def cmd(args):
    try:
        out = subprocess.Popen(args, stdout=subprocess.PIPE,
                               stderr=open(os.devnull, "w")).communicate()[0]
        return out.decode("utf-8", "replace").strip()
    except OSError:
        return ""


def ler(arq):
    try:
        with open(arq) as f:
            return f.read()
    except (IOError, OSError):
        return ""


def ip_atual():
    for linha in cmd(["ip", "-4", "-o", "addr", "show", "scope", "global"]).splitlines():
        p = linha.split()
        if "inet" in p:
            return p[p.index("inet") + 1].split("/")[0]
    return ""


def tempo_ligado():
    try:
        s = int(float(ler("/proc/uptime").split()[0]))
    except (ValueError, IndexError):
        return "?"
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m = s // 60
    return ("%dd %dh %02dmin" % (d, h, m)) if d else ("%dh %02dmin" % (h, m))


def memoria():
    v = {}
    for linha in ler("/proc/meminfo").splitlines():
        p = linha.split()
        if len(p) >= 2:
            v[p[0].rstrip(":")] = int(p[1])
    total = v.get("MemTotal", 0)
    livre = v.get("MemFree", 0) + v.get("Buffers", 0) + v.get("Cached", 0)
    if not total:
        return "?", 0
    usada = total - livre
    return "%d de %d MB" % (usada // 1024, total // 1024), usada / total


def disco():
    try:
        st = os.statvfs("/")
    except OSError:
        return "?", 0
    total = st.f_blocks * st.f_frsize
    usado = total - st.f_bfree * st.f_frsize
    if not total:
        return "?", 0
    return "%.2f de %.1f GB" % (usado / 1e9, total / 1e9), usado / total


def cpu_amostra():
    p = ler("/proc/stat").splitlines()[:1]
    if not p:
        return None
    n = [int(x) for x in p[0].split()[1:]]
    return sum(n), n[3] + (n[4] if len(n) > 4 else 0)


def roms():
    lista = []
    for ext in ("gb", "gbc", "GB", "GBC"):
        lista += glob.glob(os.path.join(ROMS, "*." + ext))
    return sorted(lista)


def nome_rom(arq):
    n = os.path.splitext(os.path.basename(arq))[0]
    return n.replace("-", " ").replace("_", " ").title()


PAG_ARQ = os.environ.get("LSA_PAGINA", "/tmp/lsa-inicio-pag")      # pagina da tela inicial (volta nela depois do jogo/C-2)
PAGINAS_INICIO = 3                   # 1: Relogio/Sistema/Sobre  2: Futebol/F1/Cotacao/Noticias/Avioes  3: C-2 e jogos
NOT_POR_PAG = 3
ARRASTO_MIN = 45                     # pixels na horizontal para contar como deslizar


def brl(v):
    """5.5582 -> 'R$ 5,56'; 334515 -> 'R$ 334.515'."""
    if v is None:
        return "–"
    if v >= 1000:
        return "R$ " + "{:,.0f}".format(v).replace(",", ".")
    return "R$ " + ("%.2f" % v).replace(".", ",")


def ler_pagina_inicio():
    try:
        with open(PAG_ARQ) as f:
            return max(0, min(PAGINAS_INICIO - 1, int(f.read().strip())))
    except (IOError, OSError, ValueError):
        return 0


def c2_resumo():
    """Linha curta com o estado salvo do C-2 para o botao do menu."""
    try:
        with open(C2_ESTADO) as f:
            e = json.load(f)
    except (IOError, OSError, ValueError):
        return "robô virtual"
    if e.get("desligado"):
        return "sem bateria!"
    if e.get("dormindo"):
        return "dormindo"
    menor = min(("bateria", "alegria", "oleo"), key=lambda k: e.get(k, 100))
    if e.get(menor, 100) < 35:
        return {"bateria": "pouca bateria", "alegria": "entediado", "oleo": "precisa de óleo"}[menor]
    return "bateria %d%%" % int(e.get("bateria", 0))


class BotoesPlaca(object):
    """Le os botoes da placa (gpio-keys) direto do evdev, sem bloquear.

    Pega o dispositivo so para si (EVIOCGRAB) enquanto a tela esta aberta, para
    as teclas nao chegarem duplicadas pelo console nem ao servico lsa-botoes.
    """
    FMT = str("llHHi")
    TAM = struct.calcsize(FMT)

    def __init__(self, dev):
        self.fd = None
        self.log = None
        try:
            self.fd = os.open(dev, os.O_RDONLY | os.O_NONBLOCK)
        except OSError:
            return
        try:
            import fcntl
            fcntl.ioctl(self.fd, 0x40044590, 1)     # EVIOCGRAB
        except (ImportError, IOError, OSError):
            pass
        try:
            self.log = open(BOTOES_LOG, "a")
        except (IOError, OSError):
            pass

    def le(self):
        out = []
        if self.fd is None:
            return out
        while True:
            try:
                dados = os.read(self.fd, self.TAM * 16)
            except OSError as e:
                if e.errno not in (errno.EAGAIN, errno.EWOULDBLOCK):
                    self.fd = None
                break
            if not dados:
                break
            for i in range(0, len(dados) - self.TAM + 1, self.TAM):
                _, _, tipo, cod, val = struct.unpack(self.FMT, dados[i:i + self.TAM])
                if tipo == EV_KEY and val == 1:
                    out.append(cod)
                    if self.log:
                        self.log.write("%s tecla %d\n" % (time.strftime("%H:%M:%S"), cod))
                        self.log.flush()
        return out


# --------------------------------------------------------------- desenho ----
def ret_arredondado(sup, cor, r, raio=8, borda=0):
    """pygame 1.9.1 nao tem border_radius: monta com retangulos e circulos."""
    r = pygame.Rect(r)
    raio = min(raio, r.w // 2, r.h // 2)
    if borda:
        # pygame 1.9.1: arco com espessura maior que o raio da ValueError (derrubava a tela)
        raio = min(max(raio, borda), r.w // 2, r.h // 2) if raio else 0
        borda_arco = min(borda, raio)
        pygame.draw.line(sup, cor, (r.x + raio, r.y), (r.right - raio - 1, r.y), borda)
        pygame.draw.line(sup, cor, (r.x + raio, r.bottom - 1), (r.right - raio - 1, r.bottom - 1), borda)
        pygame.draw.line(sup, cor, (r.x, r.y + raio), (r.x, r.bottom - raio - 1), borda)
        pygame.draw.line(sup, cor, (r.right - 1, r.y + raio), (r.right - 1, r.bottom - raio - 1), borda)
        for cx, cy, a0 in ((r.x + raio, r.y + raio, 90), (r.right - raio - 1, r.y + raio, 0),
                           (r.x + raio, r.bottom - raio - 1, 180), (r.right - raio - 1, r.bottom - raio - 1, 270)):
            ret = pygame.Rect(cx - raio, cy - raio, raio * 2 + 1, raio * 2 + 1)
            if borda_arco:
                pygame.draw.arc(sup, cor, ret, math.radians(a0), math.radians(a0 + 90), borda_arco)
        return
    sup.fill(cor, r.inflate(-raio * 2, 0))
    sup.fill(cor, r.inflate(0, -raio * 2))
    for cx, cy in ((r.x + raio, r.y + raio), (r.right - raio - 1, r.y + raio),
                   (r.x + raio, r.bottom - raio - 1), (r.right - raio - 1, r.bottom - raio - 1)):
        pygame.draw.circle(sup, cor, (cx, cy), raio)


def ret_gradiente(sup, r, cima, baixo, raio=10):
    """Retangulo arredondado com gradiente vertical (linha a linha)."""
    r = pygame.Rect(r)
    raio = min(raio, r.w // 2, r.h // 2)
    for i in range(r.h):
        if i < raio:
            dy = raio - i - 0.5
        elif i >= r.h - raio:
            dy = i - (r.h - raio) + 0.5
        else:
            dy = 0
        dx = raio - int(math.sqrt(max(0, raio * raio - dy * dy))) if dy else 0
        cor = mistura(cima, baixo, i / max(1, r.h - 1))
        pygame.draw.line(sup, cor, (r.x + dx, r.y + i), (r.right - 1 - dx, r.y + i))


class Pincel(object):
    """Desenha em coordenadas de icone (unidade ~ 1px a escala 1, centro 0,0)."""

    def __init__(self, sup, cx, cy, e, cor):
        self.s, self.cx, self.cy, self.e, self.cor = sup, cx, cy, e, cor

    def p(self, x, y):
        return (int(round(self.cx + x * self.e)), int(round(self.cy + y * self.e)))

    def w(self, w):
        return max(1, int(round(w * self.e)))

    def linha(self, x1, y1, x2, y2, w=2, cor=None):
        pygame.draw.line(self.s, cor or self.cor, self.p(x1, y1), self.p(x2, y2), self.w(w))
        if w >= 2:   # pontas arredondadas
            for x, y in ((x1, y1), (x2, y2)):
                pygame.draw.circle(self.s, cor or self.cor, self.p(x, y), max(1, self.w(w) // 2))

    def circ(self, x, y, r, w=0, cor=None):
        rr = max(1, int(round(r * self.e)))
        pygame.draw.circle(self.s, cor or self.cor, self.p(x, y), rr, self.w(w) if w else 0)

    def ret(self, x, y, w, h, raio=0, borda=0, cor=None):
        x0, y0 = self.p(x, y)
        ret_arredondado(self.s, cor or self.cor, (x0, y0, int(w * self.e), int(h * self.e)),
                        int(raio * self.e), self.w(borda) if borda else 0)

    def poli(self, pts, w=0, cor=None):
        pygame.draw.polygon(self.s, cor or self.cor, [self.p(x, y) for x, y in pts], self.w(w) if w else 0)

    def arco(self, x, y, rw, rh, a0, a1, w=2, cor=None):
        x0, y0 = self.p(x - rw, y - rh)
        r = pygame.Rect(x0, y0, int(rw * 2 * self.e), int(rh * 2 * self.e))
        pygame.draw.arc(self.s, cor or self.cor, r, a0, a1, self.w(w))

    def elipse(self, x, y, rw, rh, w=0, cor=None):
        x0, y0 = self.p(x - rw, y - rh)
        pygame.draw.ellipse(self.s, cor or self.cor, (x0, y0, int(rw * 2 * self.e), int(rh * 2 * self.e)),
                            self.w(w) if w else 0)


def desenha_icone(sup, tipo, cx, cy, cor, e=1.0):
    p = Pincel(sup, cx, cy, e, cor)
    if tipo == "doom":
        p.circ(0, 0, 16, 2)
        p.circ(0, 0, 4)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p.linha(dx * 9, dy * 9, dx * 22, dy * 22, 2)
    elif tipo == "gb":
        p.ret(-14, -20, 28, 40, 4, 2)
        p.ret(-9, -15, 18, 13, 1)
        p.linha(-9, 9, -3, 9, 2)
        p.linha(-6, 6, -6, 12, 2)
        p.circ(6, 7, 2.2)
        p.circ(10, 12, 2.2)
    elif tipo == "c2":
        p.ret(-16, -11, 32, 24, 5, 2)          # cabeca (sem antena: camera em cima, como o C-2 v2)
        p.ret(-7, -19, 14, 8, 2, 2)
        p.circ(0, -15, 2, cor=LARANJA)
        p.ret(-10, -4, 6, 6, 1)                # olhos de LED quadrados
        p.ret(4, -4, 6, 6, 1)
        for i in (-6, -2, 2, 6):               # boca de LEDs
            p.ret(i - 1, 6, 3, 3)
        p.linha(-21, -3, -21, 5, 2)
        p.linha(20, -3, 20, 5, 2)
    elif tipo == "onibus":
        p.ret(-15, -19, 30, 34, 6, 2)                    # carroceria
        p.ret(-11, -14, 22, 13, 2)                       # para-brisa
        p.linha(-9, -17, 9, -17, 2)                      # letreiro
        p.circ(-8, 7, 3)                                 # farois
        p.circ(8, 7, 3)
        p.ret(-13, 15, 6, 5)                             # rodas
        p.ret(7, 15, 6, 5)
    elif tipo == "f1":
        p.linha(-14, -18, -14, 19, 2)                    # mastro
        for i in range(4):
            for j in range(3):
                x, y = -12 + i * 7, -17 + j * 7
                if (i + j) % 2 == 0:
                    p.ret(x, y, 7, 7)
        p.ret(-12, -17, 28, 21, 0, 1)
    elif tipo == "noticias":
        p.ret(-16, -15, 32, 30, 3, 2)
        p.ret(-11, -10, 22, 5)                           # manchete
        p.linha(-11, -1, 11, -1, 2)
        p.linha(-11, 5, -1, 5, 2)
        p.linha(-11, 10, -1, 10, 2)
        p.ret(3, 3, 8, 8, 0, 2)                          # foto
    elif tipo == "aviao":
        forma = [(0, -19), (3, -13), (3, -4), (18, 5), (18, 9), (3, 5), (3, 12), (8, 16), (8, 19),
                 (0, 17), (-8, 19), (-8, 16), (-3, 12), (-3, 5), (-18, 9), (-18, 5), (-3, -4), (-3, -13)]
        a = math.radians(45)
        p.poli([(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in forma])
    elif tipo == "cotacao":
        p.linha(-18, 16, 18, 16, 2)                      # eixo
        p.linha(-18, 16, -18, -16, 2)
        p.linha(-13, 8, -5, 0, 2)
        p.linha(-5, 0, 2, 5, 2)
        p.linha(2, 5, 13, -8, 2)
        p.poli([(9, -11), (17, -13), (15, -5)])          # ponta da seta
        p.circ(10, 9, 5, 2, cor=AMARELO)                 # moeda
    elif tipo == "sistema":
        p.ret(-13, -13, 26, 26, 3, 2)
        p.ret(-6, -6, 12, 12, 1)
        for i in (-6, 0, 6):
            p.linha(i, -13, i, -19, 2)
            p.linha(i, 13, i, 18, 2)
            p.linha(-13, i, -19, i, 2)
            p.linha(13, i, 18, i, 2)
    elif tipo == "sobre":
        p.circ(0, 0, 18, 2)
        p.circ(0, -8, 3)
        p.ret(-2.5, -2, 5, 13, 1)
    elif tipo == "terminal":
        p.ret(-20, -15, 40, 30, 4, 2)
        p.linha(-12, -6, -5, 0, 2)
        p.linha(-5, 0, -12, 6, 2)
        p.linha(-1, 7, 11, 7, 2)
    elif tipo == "desligar":
        p.arco(0, 1, 16, 16, math.radians(125), math.radians(415), 2.5)
        p.linha(0, -19, 0, -3, 3)
    elif tipo == "reiniciar":
        p.arco(0, 0, 15, 15, math.radians(40), math.radians(330), 2.5)
        p.poli([(13, -14), (14, -3), (4, -6)])
    elif tipo == "voltar":
        p.linha(-14, 0, 14, 0, 3)
        p.linha(-14, 0, -4, -10, 3)
        p.linha(-14, 0, -4, 10, 3)
    elif tipo == "drone":
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            p.linha(0, 0, dx * 11, dy * 8, 2)
            p.elipse(dx * 13, dy * 9, 7, 3, 1)
        p.ret(-4, -3, 9, 7)
    elif tipo == "barco":
        p.poli([(-18, 4), (18, 4), (12, 12), (-12, 12)])
        p.linha(-2, 4, -2, -14, 2)
        p.poli([(0, -13), (12, 1), (0, 1)], 2)
        for x in range(-20, 20, 8):
            p.arco(x + 4, 16, 4, 3, math.pi, 2 * math.pi, 1)
    elif tipo == "rover":
        p.ret(-17, -6, 34, 12, 3, 2)
        p.linha(8, -6, 8, -14, 2)
        p.circ(8, -15, 3)
        for x in (-11, 0, 11):
            p.circ(x, 11, 5, 2)
    elif tipo == "controle":
        p.ret(-21, -11, 42, 24, 10)
        p.linha(-13, 1, -5, 1, 3, cor=(0, 0, 0, 0))
        p.linha(-9, -3, -9, 5, 3, cor=(0, 0, 0, 0))
        p.circ(7, -1, 3, cor=(0, 0, 0, 0))
        p.circ(13, 4, 3, cor=(0, 0, 0, 0))
    elif tipo == "foto":
        p.ret(-8, -17, 14, 7, 2)
        p.ret(-20, -11, 40, 28, 5)
        p.circ(0, 3, 10, cor=(0, 0, 0, 0))
        p.circ(0, 3, 6)
        p.circ(13, -5, 2, cor=(0, 0, 0, 0))
    elif tipo == "futebol":
        p.circ(0, 0, 18, 2.5)
        pts = [(math.cos(math.radians(-90 + i * 72)) * 7, math.sin(math.radians(-90 + i * 72)) * 7) for i in range(5)]
        p.poli(pts)
        for x, y in pts:
            p.linha(x, y, x * 2.0, y * 2.0, 2)
            p.circ(x * 2.35, y * 2.35, 4)          # gomos na borda
    elif tipo == "internet":
        p.arco(0, 6, 20, 20, math.radians(40), math.radians(140), 2.5)
        p.arco(0, 6, 13, 13, math.radians(40), math.radians(140), 2.5)
        p.arco(0, 6, 6, 6, math.radians(40), math.radians(140), 2.5)
        p.circ(0, 8, 3)
    elif tipo == "morse":
        p.circ(-14, -6, 4)
        p.ret(-6, -9, 20, 6, 3)
        p.circ(-14, 8, 4)
        p.circ(-3, 8, 4)
        p.ret(5, 5, 14, 6, 3)
    elif tipo == "relogio":
        p.circ(0, 0, 18, 2.5)
        p.linha(0, 0, 0, -11, 3)
        p.linha(0, 0, 8, 4, 3)
        p.circ(0, 0, 2.5)
    elif tipo in ("sol", "lua", "nuvem", "sol_nuvem", "lua_nuvem", "chuva", "garoa", "tempestade",
                  "neblina", "neve"):
        amarelo, branco, cinza = (255, 205, 70), (232, 238, 248), (170, 182, 204)
        if tipo in ("sol", "sol_nuvem"):
            cx0, cy0, r0 = (0, 0, 9) if tipo == "sol" else (-7, -7, 7)
            p.circ(cx0, cy0, r0, cor=amarelo)
            for i in range(8):
                a = i * math.pi / 4
                p.linha(cx0 + math.cos(a) * (r0 + 4), cy0 + math.sin(a) * (r0 + 4),
                        cx0 + math.cos(a) * (r0 + 8), cy0 + math.sin(a) * (r0 + 8), 2.2, cor=amarelo)
        if tipo in ("lua", "lua_nuvem"):
            cx0, cy0 = (0, 0) if tipo == "lua" else (-7, -8)
            p.circ(cx0, cy0, 11, cor=(240, 236, 200))
            p.circ(cx0 + 6, cy0 - 4, 9, cor=(0, 0, 0, 0))
        if tipo not in ("sol", "lua"):
            cor_n = cinza if tipo in ("chuva", "tempestade", "neblina") else branco
            dy = -4 if tipo in ("chuva", "garoa", "tempestade", "neve") else 2
            p.circ(-8, dy + 3, 8, cor=cor_n)
            p.circ(2, dy - 2, 10, cor=cor_n)
            p.circ(11, dy + 4, 7, cor=cor_n)
            p.ret(-16, dy + 3, 34, 9, 4, cor=cor_n)
            if tipo in ("chuva", "garoa"):
                for x in (-9, -1, 7, 15) if tipo == "chuva" else (-6, 4, 12):
                    p.linha(x, dy + 15, x - 3, dy + 22, 2, cor=(90, 190, 255))
            elif tipo == "tempestade":
                p.poli([(2, dy + 12), (-5, dy + 22), (0, dy + 22), (-3, dy + 30), (7, dy + 18), (2, dy + 18)],
                       cor=amarelo)
            elif tipo == "neve":
                for x in (-8, 1, 10):
                    p.circ(x, dy + 18, 2, cor=branco)
            elif tipo == "neblina":
                for i, y in enumerate((dy + 14, dy + 19)):
                    p.linha(-16 + i * 4, y, 16 + i * 2, y, 2, cor=cinza)
    elif tipo == "humanoide":
        p.circ(0, -13, 5, 2)
        p.ret(-7, -6, 14, 15, 3, 2)
        p.linha(-7, -4, -14, 6, 2)
        p.linha(7, -4, 14, 6, 2)
        p.linha(-4, 9, -5, 19, 2)
        p.linha(4, 9, 5, 19, 2)


def icone_suave(tipo, cor, e=1.0):
    """Icone desenhado em 2x e reduzido (antialias barato), com transparencia."""
    lado = int(56 * e)
    tela = pygame.Surface((lado * 2, lado * 2), pygame.SRCALPHA, 32)
    tela.fill((0, 0, 0, 0))
    desenha_icone(tela, tipo, lado, lado, cor, e * 2)
    try:
        return pygame.transform.smoothscale(tela, (lado, lado))
    except (pygame.error, ValueError):
        return pygame.transform.scale(tela, (lado, lado))


class Botao(object):
    def __init__(self, ret, chave, rotulo, icone=None, cor=CIANO, sub="", estilo="bloco"):
        self.ret = pygame.Rect(ret)
        self.chave = chave
        self.rotulo = rotulo
        self.icone = icone
        self.cor = cor
        self.sub = sub
        self.estilo = estilo     # bloco (menu), barra (lista), simples (rodape)


class Tela(object):
    def __init__(self, saida):
        self.saida = saida
        pygame.init()
        fbcon = os.environ.get("SDL_VIDEODRIVER") == "fbcon"
        self.sup = pygame.display.set_mode((W, H), pygame.FULLSCREEN if fbcon else 0, 16)
        pygame.display.set_caption("LSA")
        try:
            pygame.mouse.set_visible(False)
        except pygame.error:
            pass
        self.f_lsa = fonte(40, True)
        self.f_rel = fonte(30, True)
        self.f_gra = fonte(24, True)
        self.f_med = fonte(16, True)
        self.f_txt = fonte(15)
        self.f_peq = fonte(12)
        self.f_peq_n = fonte(12, True)
        self.cache = {}
        self.icones = {}
        self.telas = {}
        self.modo = "inicio"
        self.confirma = None
        self.pagina = 0
        self.inicio_pag = ler_pagina_inicio()   # 0: Relogio/Sistema/Sobre  1: Jogos/C-2/Futebol
        self.moeda_sel = "USD"
        self.not_sel = 0
        self.not_assunto = 0
        self.av_vista = "mundo"
        self.f1_tab = "pilotos"
        self.f1_cache = (None, {})
        self.onibus_cache = (None, {})
        self.not_cache = (None, [])
        self.avioes_cache = (None, None, 0, 0)
        self.avioes_visto = 0
        self.aviso = None                     # (faixa, inicio) enquanto um aviso esta na tela
        try:
            self.aviso_mt = os.path.getmtime(AVISO_ARQ)   # aviso de antes de abrir nao aparece
        except OSError:
            self.aviso_mt = None
        self.arrasto = None                     # (x, y) onde o dedo encostou na tela inicial
        self.lista_roms = []
        self.foco = None
        self.info = {}
        self.info_em = 0
        self.cpu_ant = cpu_amostra()
        self.cpu = 0.0
        self.ip = ip_atual()
        self.ip_em = time.time()
        self.t0 = time.time()
        self.ultimo_uso = time.time()
        self.descanso = False
        self.c2_txt = c2_resumo()
        self.roms_cache = roms()
        self.fundo = self.monta_fundo()
        self.logo = imagem(LOGO, True)
        self.logo_peq = None
        if self.logo:
            lw, lh = self.logo.get_size()
            self.logo_peq = pygame.transform.smoothscale(self.logo, (lw * 18 // lh, 18))
            self.logo = pygame.transform.smoothscale(self.logo, (lw * 40 // lh, 40))
        self.pucrs = imagem(PUCRS)
        self.pucrs_peq = imagem(PUCRS_PEQ)
        self.placa = BotoesPlaca(BOTOES_DEV)
        self.hw = None                    # buzzer e LEDs (placa.py, mesma pasta)
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import placa
            self.placa_mod = placa
            self.hw = placa.Placa()
        except Exception as ex:
            print("sem buzzer/LEDs:", ex, file=sys.stderr)
        self.morse_txt = "LSA"
        self.morse_pos = -1
        self.morse_tocando = False
        self.morse_parar = False
        self.base = pygame.Surface((W, H))
        self.chave_base = None
        self.chave_tela = None
        self.gal_em = 0
        self.mascote = None
        self.faixa = self.brilho = None
        self.blocos = {}
        self.kernel = cmd(["uname", "-r"])
        # Wi-Fi (Sistema > Internet > Wi-Fi); a rede fica em lsa_wifi.py, rodando em threads
        self.wifi_redes = []
        self.wifi_salvas = {}
        self.wifi_st = {}
        self.wifi_msg = ""
        self.wifi_msg_cor = CINZA
        self.wifi_ver = 0                 # muda quando uma thread traz dado novo (redesenha)
        self.wifi_buscando = False
        self.wifi_conectando = False
        self.wifi_busca_em = 0
        self.wifi_st_em = 0
        self.wifi_falhou = set()          # redes salvas que nao conectaram: pedem a senha de novo
        self.wifi_alvo = None
        self.wifi_senha = ""
        self.wifi_maiusc = False
        self.wifi_simb = False
        self.wifi_mostra = False
        self.wifi_aviso_senha = ""

    # ---- util
    def texto(self, txt, f, cor):
        k = (txt, id(f), cor)
        s = self.cache.get(k)
        if s is None:
            if len(self.cache) > 300:
                self.cache.clear()
            s = self.cache[k] = f.render(txt, True, cor)
        return s

    def escreve(self, txt, f, cor, pos, alinha="esq", sup=None):
        s = self.texto(txt, f, cor)
        x, y = pos
        if alinha == "centro":
            x -= s.get_width() // 2
        elif alinha == "dir":
            x -= s.get_width()
        (sup or self.sup).blit(s, (x, y))
        return s.get_width()

    def icone(self, tipo, cor, e=1.0):
        k = (tipo, cor, e)
        if k not in self.icones:
            self.icones[k] = icone_suave(tipo, cor, e)
        return self.icones[k]

    def poe_icone(self, sup, tipo, cx, cy, cor, e=1.0):
        s = self.icone(tipo, cor, e)
        sup.blit(s, (cx - s.get_width() // 2, cy - s.get_height() // 2))

    def monta_fundo(self):
        f = pygame.Surface((W, H))
        # gradiente escuro + grade fina (fica parado, montado uma vez)
        for y in range(H):
            f.fill(mistura((14, 22, 40), (6, 10, 20), y / H), (0, y, W, 1))
        return f

    def salva_tela(self):
        """Grava a tela atual em RGB565 (formato do /dev/fb0) para o script mostrar."""
        try:
            s16 = pygame.Surface((W, H), 0, 16, (0xF800, 0x07E0, 0x001F, 0))
            s16.blit(self.sup, (0, 0))
            dados = s16.get_buffer().raw
            pitch = s16.get_pitch()
            if pitch != W * 2:
                dados = b"".join(dados[y * pitch:y * pitch + W * 2] for y in range(H))
            with open(TELA_RAW, "wb") as f:
                f.write(dados)
        except (pygame.error, IOError, OSError, AttributeError, ValueError):
            pass

    def sai(self, acao):
        aviso = {"doom": ("doom", "Abrindo Doom...", "K7 ou K8 voltam para o menu do LSA."),
                 "c2": ("c2", "Acordando o C-2...", "K7 ou K8 voltam para o menu do LSA."),
                 "desligar": ("desligar", "Desligando...", "Espere uns 20 segundos antes de tirar da tomada."),
                 "reiniciar": ("reiniciar", "Reiniciando...", "A tela do LSA volta sozinha.")}.get(acao)
        if acao.startswith("gb:"):
            aviso = ("gb", "Abrindo %s..." % nome_rom(acao[3:]), "K7 ou K8 voltam para o menu do LSA.")
        if aviso:
            self.carregando(*aviso)
            self.salva_tela()
        try:
            with open(PAG_ARQ, "w") as f:
                f.write("%d\n" % self.inicio_pag)
        except (IOError, OSError):
            pass
        with open(self.saida, "w") as f:
            f.write(acao + "\n")
        raise SystemExit

    # ---- cabecalho
    def cabecalho(self, sup, titulo=None):
        sup.fill(CAB, (0, 0, W, CAB_ALT))
        x0 = 16
        if titulo:
            x = x0
            if self.logo_peq:
                sup.blit(self.logo_peq, (x, 12))
                x += self.logo_peq.get_width() + 8
            if self.pucrs_peq:
                sup.blit(self.pucrs_peq, (x, 15))
            self.escreve(titulo, self.f_gra, CAB_TXT, (x0, 37), sup=sup)
        else:
            larg = 0
            if self.logo:
                sup.blit(self.logo, (x0, 8))
                larg = self.logo.get_width()
            else:
                larg = self.escreve("LSA", self.f_lsa, AZUL_PUC, (x0, 4), sup=sup)
            if self.pucrs:
                sup.blit(self.pucrs, (x0 + larg + 14, 19))
            self.escreve("Laboratório de Sistemas Autônomos", self.f_txt, CAB_CINZA, (x0 + 1, 52), sup=sup)
        self.linha_topo(sup, 0)

    def relogio(self, sup):
        agora = time.time()
        sup.fill(CAB, (W - 110, 0, 110, CAB_ALT))
        if agora > RELOGIO_OK:
            lt = time.localtime(agora)
            self.escreve(time.strftime("%H:%M", lt), self.f_rel, CAB_TXT, (W - 16, 4), "dir", sup)
            data = "%s, %d %s" % (DIAS[lt.tm_wday], lt.tm_mday, MESES[lt.tm_mon - 1])
            self.escreve(data, self.f_peq, CAB_CINZA, (W - 16, 38), "dir", sup)
        else:
            self.escreve("--:--", self.f_rel, CAB_CINZA, (W - 16, 4), "dir", sup)
            self.escreve("acertando hora", self.f_peq, CAB_CINZA, (W - 16, 38), "dir", sup)
        txt = self.ip or "sem rede"
        larg = self.texto(txt, self.f_peq, CAB_CINZA).get_width()
        pygame.draw.circle(sup, (30, 170, 80) if self.ip else VERMELHO, (W - 16 - larg - 8, 61), 3)
        self.escreve(txt, self.f_peq, CAB_CINZA, (W - 16, 54), "dir", sup)

    def linha_topo(self, sup, agora):
        """Faixa azul sob o topo com um brilho que corre (duas imagens prontas, 480x2)."""
        if self.faixa is None:
            self.faixa = pygame.Surface((W, 2))
            for x in range(0, W, 4):
                self.faixa.fill(mistura(AZUL_PUC, AZUL_PUC_CLARO, x / W), (x, 0, 4, 2))
            self.brilho = pygame.Surface((80, 2))
            for x in range(0, 80, 2):
                self.brilho.fill(mistura(AZUL_PUC_CLARO, (255, 255, 255), 1 - abs(x - 40) / 40.0), (x, 0, 2, 2))
        sup.blit(self.faixa, (0, CAB_ALT))
        if agora:
            pos = int(((agora - self.t0) % 4.0) / 4.0 * (W + 160)) - 80
            sup.blit(self.brilho, (pos, CAB_ALT))

    def radar(self, cx, cy, agora):
        """Simbolo animado: radar varrendo com um alvo (sistema autonomo 'vendo')."""
        sup = self.sup
        r = 26
        pygame.draw.circle(sup, (230, 236, 244), (cx, cy), 30)
        pygame.draw.circle(sup, (14, 30, 48), (cx, cy), r)
        pygame.draw.circle(sup, CIANO_ESC, (cx, cy), r, 1)
        pygame.draw.circle(sup, CIANO_ESC, (cx, cy), r * 2 // 3, 1)
        pygame.draw.circle(sup, CIANO_ESC, (cx, cy), r // 3, 1)
        ang = (agora - self.t0) * 2.2
        for i in range(5):
            a = ang - i * 0.12
            c = tuple(int(v * (1 - i / 5.0)) for v in CIANO)
            pygame.draw.line(sup, c, (cx, cy), (cx + int(math.cos(a) * r), cy + int(math.sin(a) * r)), 2)
        alvo_a = 0.9
        dif = (ang - alvo_a) % (2 * math.pi)
        brilho = max(0.25, 1 - dif / 2.5)
        cor = tuple(int(v * brilho) for v in LARANJA)
        pygame.draw.circle(sup, cor, (cx + int(math.cos(alvo_a) * r * 0.6), cy + int(math.sin(alvo_a) * r * 0.6)), 3)

    # ---- botoes
    def desenha_botao(self, sup, b, apertado=False):
        """Botao pronto em cache (com o fundo de tras dos cantos); montar um leva ~50 ms na placa."""
        k = (b.ret.topleft, b.ret.size, b.chave, b.rotulo, b.sub, b.estilo, b.cor, apertado, self.confirma is not None)
        s = self.blocos.get(k)
        if s is None:
            s = pygame.Surface(b.ret.size)
            s.blit(sup, (0, 0), b.ret)
            b2 = Botao((0, 0) + b.ret.size, b.chave, b.rotulo, b.icone, b.cor, b.sub, b.estilo)
            self.desenha_botao_agora(s, b2, apertado)
            if len(self.blocos) > 80:
                self.blocos.clear()
            self.blocos[k] = s
        sup.blit(s, b.ret.topleft)

    def desenha_botao_agora(self, sup, b, apertado=False):
        r = b.ret
        if b.estilo == "bloco":
            ret_gradiente(sup, r, GRAD_CIMA_ON if apertado else GRAD_CIMA,
                          GRAD_BAIXO_ON if apertado else GRAD_BAIXO, 12)
            ret_arredondado(sup, mistura(BORDA, b.cor, 0.6) if apertado else (36, 54, 86), r, 12, 1)
            alto = r.h > 100
            self.poe_icone(sup, b.icone, r.centerx, r.y + (50 if alto else 34), b.cor, 1.45 if alto else 1.1)
            if b.sub:
                self.escreve(b.rotulo, self.f_med, BRANCO, (r.centerx, r.bottom - 42), "centro", sup)
                self.escreve(b.sub, self.f_peq, CINZA, (r.centerx, r.bottom - 22), "centro", sup)
            else:
                self.escreve(b.rotulo, self.f_med, BRANCO, (r.centerx, r.bottom - 28), "centro", sup)
        elif b.estilo == "compacto":
            ret_gradiente(sup, r, GRAD_CIMA_ON if apertado else GRAD_CIMA,
                          GRAD_BAIXO_ON if apertado else GRAD_BAIXO, 12)
            ret_arredondado(sup, mistura(BORDA, b.cor, 0.6) if apertado else (36, 54, 86), r, 12, 1)
            self.poe_icone(sup, b.icone, r.x + 32, r.centery, b.cor, 0.85)
            x = r.x + 60
            if b.sub:
                self.escreve(b.rotulo, self.f_med, BRANCO, (x, r.centery - 19), sup=sup)
                sub = b.sub
                if self.f_peq.size(sub)[0] > r.right - x - 6:
                    while self.f_peq.size(sub + "...")[0] > r.right - x - 6 and len(sub) > 1:
                        sub = sub[:-1]
                    sub = sub.rstrip() + "..."
                self.escreve(sub, self.f_peq, CINZA, (x, r.centery + 3), sup=sup)
            else:
                self.escreve(b.rotulo, self.f_med, BRANCO, (x, r.centery - 10), sup=sup)
        elif b.estilo == "vazio":
            ret_gradiente(sup, r, GRAD_CIMA_ON if apertado else GRAD_CIMA,
                          GRAD_BAIXO_ON if apertado else GRAD_BAIXO, 10)
            ret_arredondado(sup, (36, 54, 86), r, 10, 1)
        elif b.estilo == "barra":
            ret_gradiente(sup, r, GRAD_CIMA_ON if apertado else GRAD_CIMA,
                          GRAD_BAIXO_ON if apertado else GRAD_BAIXO, 10)
            ret_arredondado(sup, BORDA, r, 10, 1)
            if b.icone:
                self.poe_icone(sup, b.icone, r.x + 24, r.centery, b.cor, 0.6)
            s = self.texto(b.rotulo, self.f_med, BRANCO)
            sup.blit(s, (r.x + 48, r.centery - s.get_height() // 2))
            self.escreve("›", self.f_gra, CINZA, (r.right - 14, r.centery - 15), "dir", sup)
        else:
            ret_gradiente(sup, r, GRAD_CIMA_ON if apertado else GRAD_CIMA,
                          GRAD_BAIXO_ON if apertado else GRAD_BAIXO, 10)
            ret_arredondado(sup, mistura(BORDA, b.cor, 0.35), r, 10, 1)
            s = self.texto(b.rotulo, self.f_med, b.cor)
            larg = s.get_width()
            x = r.centerx - larg // 2
            if b.icone:
                ic = self.icone(b.icone, b.cor, 0.5)
                x += ic.get_width() // 2 - 2
                sup.blit(ic, (x - ic.get_width() - 2, r.centery - ic.get_height() // 2))
            sup.blit(s, (x, r.centery - s.get_height() // 2))

    # ---- telas
    def botoes(self):
        if self.confirma:
            return [Botao((92, 196, 140, 44), "nao", "Cancelar", "voltar", BRANCO, estilo="simples"),
                    Botao((248, 196, 140, 44), "sim", self.confirma[1], self.confirma[3], VERMELHO,
                          estilo="simples")]
        if self.modo == "inicio":
            n = len(self.roms_cache)
            gb_sub = nome_rom(self.roms_cache[0]) if n == 1 else ("%d jogos" % n if n else "sem jogos")
            ic = (120, 200, 245)          # uma cor so: menu mais limpo
            paginas = [[("relogio", "Relógio", "relogio", ic, "e clima"),
                        ("sistema", "Sistema", "sistema", ic, "rede e desligar"),
                        ("sobre", "Sobre o LSA", "sobre", ic, "fotos do lab")],
                       [("futebol", "Futebol", "futebol", ic, "Grêmio e Inter"),
                        ("f1", "F1", "f1", ic, "corridas"),
                        ("cotacao", "Cotação", "cotacao", ic, "dólar e euro"),
                        ("noticias", "Notícias", "noticias", ic, "manchetes g1"),
                        ("avioes", "Aviões", "aviao", ic, "voando agora"),
                        ("onibus", "Ônibus", "onibus", ic, "Paradão PUC")],
                       [("c2", "C-2", "c2", ic, self.c2_txt),          # jogos direto, sem a tela "Jogos"
                        ("doom", "Doom", "doom", ic, "shareware"),
                        ("gb", "Game Boy", "gb", ic, gb_sub),
                        ("morse", "Morse", "morse", ic, "buzzer e LEDs")]]
            pag = paginas[self.inicio_pag]
            if len(pag) > 4:              # grade 3 x 2 com icone ao lado do nome
                out = []
                for i, (k, rot, ic, cor, sub) in enumerate(pag):
                    na_linha = min(3, len(pag) - (i // 3) * 3)          # ultima linha incompleta: centralizada
                    x0 = 10 + (3 - na_linha) * 78
                    out.append(Botao((x0 + (i % 3) * 156, 84 + (i // 3) * 76, 148, 70), k, rot, ic, cor, sub,
                                     estilo="compacto"))
                return out
            gap = 8
            bw = (W - 20 - gap * (len(pag) - 1)) // len(pag)   # 3 por pagina: 148 px; 4: 109 px
            return [Botao((10 + i * (bw + gap), 86, bw, 136), k, rot, ic, cor, sub)
                    for i, (k, rot, ic, cor, sub) in enumerate(pag)]
        if self.modo == "jogos":
            n = len(self.roms_cache)
            gb_sub = nome_rom(self.roms_cache[0]) if n == 1 else ("%d jogos" % n if n else "sem jogos")
            ic = (120, 200, 245)
            return [Botao((10, 86, 148, 132), "doom", "Doom", "doom", ic, "shareware"),
                    Botao((166, 86, 148, 132), "gb", "Game Boy", "gb", ic, gb_sub),
                    Botao((322, 86, 148, 132), "morse", "Morse", "morse", ic, "buzzer e LEDs"),
                    Botao((10, 226, 148, 40), "voltar", "Voltar", "voltar", BRANCO, estilo="simples")]
        if self.modo == "morse":
            out = []
            linhas = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
            for j, linha in enumerate(linhas):
                for i, c in enumerate(linha):
                    out.append(Botao((5 + i * 47, 128 + j * 34, 44, 30), "tecla:" + c, c, cor=BRANCO,
                                     estilo="simples"))
            out.append(Botao((5 + 9 * 47, 162, 44, 30), "apaga", "←", cor=LARANJA, estilo="simples"))
            out.append(Botao((5 + 7 * 47, 196, 91, 30), "espaco", "espaço", cor=CINZA, estilo="simples"))
            out.append(Botao((5 + 9 * 47, 196, 44, 30), "limpa", "C", cor=LARANJA, estilo="simples"))
            out.append(Botao((5, 232, 110, 36), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"))
            out.append(Botao((123, 232, 70, 36), "frase:SOS", "SOS", cor=CIANO, estilo="simples"))
            out.append(Botao((201, 232, 70, 36), "frase:LSA", "LSA", cor=CIANO, estilo="simples"))
            out.append(Botao((279, 232, 70, 36), "frase:OLA", "OLÁ", cor=CIANO, estilo="simples"))
            out.append(Botao((357, 232, 118, 36), "tocar", "Parar" if self.morse_tocando else "Tocar",
                             "desligar" if self.morse_tocando else "morse", VERDE, estilo="simples"))
            return out
        if self.modo == "sistema":
            bw = 88
            return [Botao((8 + i * (bw + 6), 226, bw, 40), k, rot, None, cor, estilo="simples")
                    for i, (k, rot, cor) in enumerate(
                        [("voltar", "Voltar", BRANCO), ("internet", "Internet", CIANO),
                         ("terminal", "Terminal", CIANO), ("reiniciar", "Reiniciar", LARANJA),
                         ("desligar", "Desligar", VERMELHO)])]
        if self.modo == "noticias":
            assuntos = self.assuntos()
            aw = (460 - 6 * (len(assuntos) - 1)) // max(1, len(assuntos))
            out = [Botao((10 + i * (aw + 6), 82, aw, 28), "assunto:%d" % i, a.get("nome", "?"), None,
                         CIANO if i == self.not_assunto else CINZA, estilo="simples")
                   for i, a in enumerate(assuntos)] if len(assuntos) > 1 else []
            n = len(self.lista_noticias())
            ini = self.pagina * NOT_POR_PAG
            out += [Botao((10, 114 + i * 40, 460, 38), "not:%d" % (ini + i), "", None, CIANO, estilo="vazio")
                    for i in range(min(NOT_POR_PAG, max(0, n - ini)))]
            out.append(Botao((10, 236, 148, 32), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"))
            if n > NOT_POR_PAG:
                out.append(Botao((322, 236, 70, 32), "ant", "‹", cor=CIANO, estilo="simples"))
                out.append(Botao((400, 236, 70, 32), "prox", "›", cor=CIANO, estilo="simples"))
            return out
        if self.modo == "noticia":
            return [Botao((10, 230, 148, 38), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"),
                    Botao((244, 230, 110, 38), "nant", "‹ Anterior", cor=CIANO, estilo="simples"),
                    Botao((360, 230, 110, 38), "nprox", "Próxima ›", cor=CIANO, estilo="simples")]
        if self.modo == "onibus":
            return [Botao((10, 230, 148, 38), "voltar", "Voltar", "voltar", BRANCO, estilo="simples")]
        if self.modo == "f1":
            return [Botao((10, 230, 148, 38), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"),
                    Botao((322, 230, 148, 38), "f1tab", "Classificação", cor=CIANO, estilo="simples")]
        if self.modo == "f1tab":
            return [Botao((10, 232, 148, 34), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"),
                    Botao((166, 232, 148, 34), "f1:pilotos", "Pilotos", cor=CIANO if self.f1_tab == "pilotos"
                          else CINZA, estilo="simples"),
                    Botao((322, 232, 148, 34), "f1:equipes", "Equipes", cor=CIANO if self.f1_tab == "equipes"
                          else CINZA, estilo="simples")]
        if self.modo == "avioes":
            if self.av_vista == "perto":
                return [Botao((258, 234, 104, 34), "av:mundo", "Mundo", cor=CIANO, estilo="simples"),
                        Botao((368, 234, 104, 34), "voltar", "Voltar", "voltar", BRANCO, estilo="simples")]
            return [Botao((262, 234, 124, 34), "av:perto", "Perto do LSA", cor=CIANO, estilo="simples"),
                    Botao((392, 234, 80, 34), "voltar", "Voltar", None, BRANCO, estilo="simples")]
        if self.modo == "cotacao":
            return [Botao((10, 84 + i * 46, 196, 42), "moeda:" + c, "", None, CIANO, estilo="vazio")
                    for i, c in enumerate(("USD", "EUR", "BTC"))] + \
                   [Botao((10, 226, 196, 40), "voltar", "Voltar", "voltar", BRANCO, estilo="simples")]
        if self.modo == "internet":
            return [Botao((10, 226, 148, 40), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"),
                    Botao((322, 226, 148, 40), "wifi", "Wi-Fi ›", cor=CIANO, estilo="simples")]
        if self.modo == "wifi":
            pag = self.wifi_redes[self.pagina * WIFI_POR_PAG:(self.pagina + 1) * WIFI_POR_PAG]
            out = [Botao((10, 102 + i * 31, 460, 29), "rede:%d" % i, "", None, CIANO, estilo="vazio")
                   for i in range(len(pag))]
            out.append(Botao((10, 234, 110, 34), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"))
            out.append(Botao((186, 234, 108, 34), "wbusca", "Procurar", cor=CIANO, estilo="simples"))
            if len(self.wifi_redes) > WIFI_POR_PAG:
                out.append(Botao((334, 234, 64, 34), "wpag:-1", "‹", cor=CIANO, estilo="simples"))
                out.append(Botao((406, 234, 64, 34), "wpag:1", "›", cor=CIANO, estilo="simples"))
            return out
        if self.modo == "wifisenha":
            if self.wifi_simb:
                linhas = [list("1234567890"), list("@#$%&*-_+") + ["⌫"], list("!?.,:;/()=")]
            else:
                l1, l2, l3 = "qwertyuiop", "asdfghjkl", "zxcvbnm"
                if self.wifi_maiusc:
                    l1, l2, l3 = l1.upper(), l2.upper(), l3.upper()
                linhas = [list(l1), list(l2) + ["⌫"], ["⇧"] + list(l3) + [".", "-"]]
            out = []
            for j, linha in enumerate(linhas):
                for i, c in enumerate(linha):
                    if c == "⌫":
                        out.append(Botao((5 + i * 47, 134 + j * 31, 44, 28), "wapaga", "←", cor=LARANJA,
                                         estilo="simples"))
                    elif c == "⇧":
                        out.append(Botao((5 + i * 47, 134 + j * 31, 44, 28), "wmaiusc", "↑",
                                         cor=CIANO if self.wifi_maiusc else CINZA, estilo="simples"))
                    else:
                        out.append(Botao((5 + i * 47, 134 + j * 31, 44, 28), "wk:" + c, c, cor=BRANCO,
                                         estilo="simples"))
            out.append(Botao((5, 228, 90, 40), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"))
            out.append(Botao((99, 228, 62, 40), "wsimb", "abc" if self.wifi_simb else "123", cor=CIANO,
                             estilo="simples"))
            out.append(Botao((165, 228, 120, 40), "wk: ", "espaço", cor=CINZA, estilo="simples"))
            out.append(Botao((289, 228, 72, 40), "wmostra", "Ocultar" if self.wifi_mostra else "Ver",
                             cor=CINZA, estilo="simples"))
            out.append(Botao((365, 228, 110, 40), "wconectar", "Conectar", cor=VERDE, estilo="simples"))
            return out
        if self.modo == "futebol":
            return [Botao((10, 226, 148, 40), "voltar", "Voltar", "voltar", BRANCO, estilo="simples")]
        if self.modo == "sobre":
            return [Botao((10, 226, 148, 40), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"),
                    Botao((322, 226, 148, 40), "galeria", "Ver fotos", "drone", CIANO, estilo="simples")]
        if self.modo == "galeria":
            return [Botao((372, 228, 100, 36), "voltar", "Voltar", "voltar", BRANCO, estilo="simples")]
        if self.modo == "roms":
            out = []
            pag = self.lista_roms[self.pagina * 3:self.pagina * 3 + 3]
            for i, arq in enumerate(pag):
                out.append(Botao((10, 86 + i * 46, 460, 40), "rom:" + arq, nome_rom(arq), "gb", VERDE,
                                 estilo="barra"))
            out.append(Botao((10, 226, 148, 40), "voltar", "Voltar", "voltar", BRANCO, estilo="simples"))
            if len(self.lista_roms) > 3:
                out.append(Botao((166, 226, 148, 40), "ant", "‹ Anterior", cor=CIANO, estilo="simples"))
                out.append(Botao((322, 226, 148, 40), "prox", "Próxima ›", cor=CIANO, estilo="simples"))
            return out
        return []

    def desenha_paginas(self, s):
        """Bolinhas da pagina e setas indicando que da para deslizar."""
        cy = 247
        for i in range(PAGINAS_INICIO):
            x = W // 2 + (i * 2 - (PAGINAS_INICIO - 1)) * 9
            if i == self.inicio_pag:
                pygame.draw.circle(s, CIANO, (x, cy), 4)
            else:
                pygame.draw.circle(s, (70, 86, 116), (x, cy), 3)
        if self.inicio_pag > 0:
            self.escreve("‹", self.f_gra, (90, 108, 140), (W // 2 - 40, cy - 16), "centro", s)
        if self.inicio_pag < PAGINAS_INICIO - 1:
            self.escreve("›", self.f_gra, (90, 108, 140), (W // 2 + 40, cy - 16), "centro", s)

    def muda_pagina(self, nova, foco=None):
        nova %= PAGINAS_INICIO
        if nova == self.inicio_pag or self.modo != "inicio":
            return
        direcao = 1 if nova > self.inicio_pag else -1
        self.inicio_pag = nova
        self.foco = foco
        self.transicao(direcao)

    def titulo_modo(self):
        if self.modo == "sistema":
            return "Sistema"
        if self.modo == "jogos":
            return "Jogos"
        if self.modo == "morse":
            return "Código Morse"
        if self.modo == "futebol":
            return "Futebol"
        if self.modo == "internet":
            return "Internet"
        if self.modo == "wifi":
            return "Wi-Fi"
        if self.modo == "wifisenha":
            return "Senha do Wi-Fi"
        if self.modo == "cotacao":
            return "Cotação"
        if self.modo in ("noticias", "noticia"):
            return "Notícias"
        if self.modo == "avioes":
            return "Aviões no ar"
        if self.modo == "f1":
            return "Fórmula 1"
        if self.modo == "onibus":
            return "Ônibus na PUC"
        if self.modo == "f1tab":
            return "F1 · Classificação"
        if self.modo == "sobre":
            return "Sobre o LSA"
        if self.modo == "galeria":
            return "Robôs do LSA"
        if self.modo == "roms":
            n = (len(self.lista_roms) + 2) // 3
            return "Game Boy" + (" (%d/%d)" % (self.pagina + 1, n) if n > 1 else "")
        return None

    def monta_tela(self):
        """Parte fixa da tela atual (sem relogio, radar, foco e dados ao vivo); fica em cache."""
        k = (self.modo, self.pagina, self.c2_txt, self.morse_tocando if self.modo == "morse" else 0,
             self.inicio_pag if self.modo == "inicio" else 0,
             self.not_assunto if self.modo in ("noticias", "noticia") else 0,
             self.av_vista if self.modo == "avioes" else 0,
             self.f1_tab if self.modo == "f1tab" else 0,
             (self.wifi_maiusc, self.wifi_simb, self.wifi_mostra,
              min(WIFI_POR_PAG, max(0, len(self.wifi_redes) - self.pagina * WIFI_POR_PAG)),
              len(self.wifi_redes) > WIFI_POR_PAG) if self.modo in ("wifi", "wifisenha") else 0)
        s = self.telas.get(k)
        if s is not None:
            return s
        s = pygame.Surface((W, H))
        s.blit(self.fundo, (0, 0))
        if self.modo not in TELA_CHEIA:
            self.cabecalho(s, self.titulo_modo())
        if self.modo == "sobre":
            self.desenha_sobre(s)
        elif self.modo == "galeria":
            self.desenha_galeria(s)
        elif self.modo == "roms" and not self.lista_roms:
            self.escreve("Nenhum jogo em " + ROMS, self.f_med, CINZA, (W // 2, 120), "centro", s)
        elif self.modo == "inicio":
            self.desenha_paginas(s)
        elif self.modo == "sistema":
            self.escreve("K1–K4 mover · K5 ok · K6 voltar · K7/K8 menu e sair dos jogos",
                         self.f_peq, CINZA, (W // 2, 207), "centro", s)
        for b in self.botoes():
            self.desenha_botao(s, b)
        self.telas[k] = s
        return s

    def compoe(self, sup):
        """Monta o quadro completo (menos radar) em sup."""
        if self.modo == "relogio":
            self.desenha_relogio(sup)
        else:
            sup.blit(self.monta_tela(), (0, 0))
        if self.modo == "galeria":
            self.relogio_foto(sup)
        elif self.modo != "relogio":
            self.relogio(sup)
        if self.modo == "sistema":
            self.desenha_info(sup)
        elif self.modo == "morse":
            self.desenha_morse(sup)
        elif self.modo == "futebol":
            self.desenha_futebol(sup)
        elif self.modo == "internet":
            self.desenha_internet(sup)
        elif self.modo == "wifi":
            self.desenha_wifi(sup)
        elif self.modo == "wifisenha":
            self.desenha_wifisenha(sup)
        elif self.modo == "cotacao":
            self.desenha_cotacao(sup)
        elif self.modo == "noticias":
            self.desenha_noticias(sup)
        elif self.modo == "noticia":
            self.desenha_noticia(sup)
        elif self.modo == "avioes":
            self.desenha_avioes(sup)
        elif self.modo == "f1":
            self.desenha_f1(sup)
        elif self.modo == "onibus":
            self.desenha_onibus(sup)
        elif self.modo == "f1tab":
            self.desenha_f1tab(sup)
        bs = self.botoes()
        if self.confirma:
            self.desenha_confirma(sup)
            bs = self.botoes()
        if self.foco is not None and self.foco < len(bs):
            r = bs[self.foco].ret.inflate(4, 4)
            ret_arredondado(sup, LARANJA, r, 13, 2)

    def desenha_confirma(self, sup):
        veu = pygame.Surface((W, H - CORPO_Y))
        veu.fill((0, 0, 0))
        veu.set_alpha(150)
        sup.blit(veu, (0, CORPO_Y))
        caixa = pygame.Rect(70, 92, 340, 162)
        ret_arredondado(sup, (8, 12, 24), caixa.move(0, 4), 14)
        ret_gradiente(sup, caixa, (40, 58, 94), (24, 36, 62), 14)
        ret_arredondado(sup, mistura(BORDA, VERMELHO, 0.4), caixa, 14, 1)
        self.poe_icone(sup, self.confirma[3], caixa.centerx, caixa.y + 30, VERMELHO, 0.75)
        self.escreve(self.confirma[2], self.f_gra, BRANCO, (caixa.centerx, caixa.y + 54), "centro", sup)
        self.escreve("Espere uns segundos antes de tirar da tomada.", self.f_peq, CINZA,
                     (caixa.centerx, caixa.y + 84), "centro", sup)
        for b in self.botoes():
            self.desenha_botao(sup, b)

    def carregando(self, ic, titulo, dica):
        """Tela mostrada enquanto o jogo carrega (fica no framebuffer ate ele abrir)."""
        s = self.sup
        s.blit(self.fundo, (0, 0))
        self.cabecalho(s)
        self.relogio(s)
        cx, cy = W // 2, 136
        cor = VERMELHO if ic in ("desligar", "doom") else (LARANJA if ic in ("c2", "reiniciar") else VERDE)
        pygame.draw.circle(s, mistura(FUNDO, cor, 0.12), (cx, cy), 40)
        pygame.draw.circle(s, mistura(BORDA, cor, 0.5), (cx, cy), 40, 1)
        self.poe_icone(s, ic, cx, cy, cor, 1.3)
        self.escreve(titulo, self.f_gra, BRANCO, (cx, 186), "centro")
        self.escreve(dica, self.f_txt, CINZA, (cx, 222), "centro")
        pygame.display.flip()

    def desenha_relogio(self, s):
        """Relogio de mesa: hora grande, data e clima de Porto Alegre (le o arquivo do lsa-clima)."""
        agora = time.time()
        if getattr(self, "_fundo_rel", None) is None:
            f = pygame.Surface((W, H))
            for y in range(H):
                f.fill(mistura((16, 26, 48), (4, 8, 18), y / float(H)), (0, y, W, 1))
            self._fundo_rel = f
            self.f_hora = fonte(78, True)
            self.f_temp = fonte(40, True)
        s.blit(self._fundo_rel, (0, 0))
        self.sombra_topo()
        if self.logo_branco:
            s.blit(self.logo_branco, (16, 12))
        self.escreve("Porto Alegre", self.f_txt, (170, 186, 214), (W - 16, 16), "dir", s)
        # hora e data
        if agora > RELOGIO_OK:
            lt = time.localtime(agora)
            larg = self.escreve(time.strftime("%H:%M", lt), self.f_hora, BRANCO, (14, 44), sup=s)
            self.escreve(time.strftime(":%S", lt), self.f_gra, (120, 200, 245), (18 + larg, 88), sup=s)
            data = "%s, %d de %s" % (DIAS_LONGOS[lt.tm_wday], lt.tm_mday, MESES_LONGOS[lt.tm_mon - 1])
            self.escreve(data, self.f_med, (190, 204, 228), (18, 132), sup=s)
        else:
            self.escreve("--:--", self.f_hora, CINZA, (14, 44), sup=s)
            self.escreve("acertando a hora...", self.f_med, CINZA, (18, 132), sup=s)
        pygame.draw.line(s, (40, 56, 90), (16, 164), (W - 16, 164))
        c = le_clima()
        if not c or agora - c.get("atualizado", 0) > 6 * 3600:
            self.escreve("Clima indisponível (sem internet?)", self.f_txt, CINZA, (W // 2, 200), "centro", s)
        else:
            txt, ic = clima_txt(c["codigo"], c.get("dia", 1))
            self.poe_icone(s, ic, 330, 84, BRANCO, 1.3)
            self.escreve("%d°" % round(c["temp"]), self.f_temp, BRANCO, (W - 16, 50), "dir", s)
            self.escreve(txt, self.f_txt, (210, 220, 238), (W - 16, 100), "dir", s)
            hoje = c["dias"][0] if c.get("dias") else None
            extra = "umidade %d%% · vento %d km/h" % (c.get("umidade", 0), round(c.get("vento", 0)))
            if hoje:
                self.escreve("mín %d° · máx %d°" % (round(hoje["min"]), round(hoje["max"])), self.f_peq,
                             (170, 186, 214), (W - 16, 120), "dir", s)
            self.escreve(extra, self.f_peq, (130, 146, 176), (W - 16, 136), "dir", s)
            # proximos dias
            for i, d in enumerate(c.get("dias", [])[1:4]):
                x = 16 + i * 156
                r = pygame.Rect(x, 174, 148, 62)
                ret_arredondado(s, (20, 32, 56), r, 10)
                try:
                    tm = time.strptime(d["data"], "%Y-%m-%d")
                    nome = DIAS[tm.tm_wday] + " " + str(tm.tm_mday)
                except ValueError:
                    nome = d["data"]
                t2, ic2 = clima_txt(d["codigo"])
                self.poe_icone(s, ic2, r.x + 28, r.centery, BRANCO, 0.75)
                self.escreve(nome, self.f_peq_n, BRANCO, (r.x + 56, r.y + 9), sup=s)
                self.escreve("%d° / %d°" % (round(d["min"]), round(d["max"])), self.f_med, (220, 228, 242),
                             (r.x + 56, r.y + 27), sup=s)
        self.escreve("toque para voltar", self.f_peq, (90, 106, 136), (W // 2, H - 22), "centro", s)

    def le_json(self, arq):
        try:
            with open(arq) as f:
                return json.load(f)
        except (IOError, OSError, ValueError):
            return None

    def escudo(self, tid, alt=34):
        k = ("escudo", tid, alt)
        if k not in self.icones:
            img = imagem(os.path.join(ESCUDOS, tid + ".png"), True)
            if img:
                w, h = img.get_size()
                img = pygame.transform.smoothscale(img, (max(1, w * alt // h), alt))
            self.icones[k] = img
        return self.icones[k]

    def desenha_futebol(self, s):
        d = self.le_json(FUTEBOL_ARQ)
        if not d or not d.get("times"):
            self.escreve("Sem dados do futebol ainda (sem internet?)", self.f_txt, CINZA, (W // 2, 140), "centro", s)
            return
        agora = time.time()
        for i, t in enumerate(d["times"][:2]):
            r = pygame.Rect(10 + i * 236, 84, 224, 136)
            cor_time = GREMIO_AZUL if t["id"] == "6273" else INTER_VERMELHO
            ret_gradiente(s, r, (28, 42, 70), (16, 24, 42), 12)
            ret_arredondado(s, mistura((40, 60, 96), cor_time, 0.5), r, 12, 1)
            s.fill(cor_time, (r.x + 12, r.y, r.w - 24, 3))
            esc = self.escudo(t["id"])
            x = r.x + 12
            if esc:
                s.blit(esc, (x, r.y + 9))
                x += esc.get_width() + 8
            self.escreve(t["nome"], self.f_med, BRANCO, (x, r.y + 16), sup=s)
            j = t.get("proximo")
            y = r.y + 50
            if j:
                if j["estado"] == "in":
                    selo, cor_selo = "AO VIVO  %s" % j.get("relogio", ""), VERMELHO
                elif j["estado"] == "post":
                    selo, cor_selo = "ENCERRADO", CINZA
                else:
                    selo, cor_selo = self.dia_jogo(j["inicio"], agora), (120, 200, 245)
                sl = self.texto(selo, self.f_peq_n, (255, 255, 255) if j["estado"] == "in" else cor_selo)
                caixa = pygame.Rect(r.x + 12, y, sl.get_width() + 14, 18)
                if j["estado"] == "in":
                    ret_arredondado(s, cor_selo, caixa, 9)
                s.blit(sl, (caixa.x + (7 if j["estado"] == "in" else 0), caixa.y + 2))
                self.escreve(j.get("liga", ""), self.f_peq, CINZA, (r.right - 12, y + 2), "dir", s)
                for k, lado in enumerate(("casa", "fora")):
                    tm = j.get(lado, {})
                    yy = y + 24 + k * 22
                    destaque = tm.get("id") == t["id"]
                    self.escreve(tm.get("nome", "?"), self.f_med if destaque else self.f_txt,
                                 BRANCO if destaque else (200, 210, 228), (r.x + 12, yy), sup=s)
                    if tm.get("gols") is not None and j["estado"] != "pre":
                        self.escreve(str(tm["gols"]), self.f_gra, BRANCO, (r.right - 14, yy - 4), "dir", s)
            u = t.get("ultimo")
            if u and u.get("casa"):
                txt = "último: %s %s x %s %s" % (u["casa"].get("nome", ""), u["casa"].get("gols", ""),
                                                 u["fora"].get("gols", ""), u["fora"].get("nome", ""))
                while self.f_peq.size(txt)[0] > r.w - 20:
                    txt = txt[:-2]
                self.escreve(txt, self.f_peq, (150, 164, 192), (r.x + 12, r.bottom - 20), sup=s)
        linhas = []
        for t in d["times"][:2]:
            for prox in (t.get("seguintes") or [])[:1]:
                adv = prox["fora"] if prox["casa"].get("id") == t["id"] else prox["casa"]
                linhas.append((t, "%s  x %s" % (self.dia_jogo(prox["inicio"], agora), adv.get("nome", "?"))))
        if not linhas:
            self.escreve("gol de um dos dois = festa no buzzer", self.f_peq, (120, 134, 160), (W - 14, 238), "dir", s)
            return
        self.escreve("depois", self.f_peq, (120, 134, 160), (172, 228 + (9 if len(linhas) == 1 else 0)), sup=s)
        for k, (t, txt) in enumerate(linhas):
            y = 228 + k * 19 + (9 if len(linhas) == 1 else 0)
            cor_time = GREMIO_AZUL if t["id"] == "6273" else INTER_VERMELHO
            s.fill(cor_time, (222, y + 3, 4, 12))
            nome = "Grêmio" if t["id"] == "6273" else "Inter" if t["id"] == "1936" else t["nome"]
            self.escreve(nome, self.f_peq_n, BRANCO, (232, y), sup=s)
            txt, f = self.cabe(txt, [self.f_peq], W - 14 - 290)
            self.escreve(txt, f, (200, 210, 228), (290, y), sup=s)

    def dia_jogo(self, inicio, agora):
        """'hoje 21:30', 'amanhã 16:00' ou 'sáb 6/12 16:00'."""
        lt = time.localtime(inicio)
        dia = "hoje" if time.localtime(agora)[:3] == lt[:3] else (
            "amanhã" if time.localtime(agora + 86400)[:3] == lt[:3] else
            "%s %d/%d" % (DIAS[lt.tm_wday], lt.tm_mday, lt.tm_mon))
        return "%s %s" % (dia, time.strftime("%H:%M", lt))

    def assuntos(self):
        """Assuntos do arquivo (relido so quando muda). Aceita o formato antigo, so com 'noticias'."""
        try:
            mt = os.path.getmtime(NOTICIAS_ARQ)
        except OSError:
            return []
        if self.not_cache[0] != mt:
            d = self.le_json(NOTICIAS_ARQ) or {}
            ass = d.get("assuntos") or [{"id": "geral", "nome": "Geral", "fonte": d.get("fonte", "g1"),
                                         "noticias": d.get("noticias", [])}]
            self.not_cache = (mt, ass)
        return self.not_cache[1]

    def assunto_atual(self):
        ass = self.assuntos()
        if not ass:
            return {}
        return ass[min(self.not_assunto, len(ass) - 1)]

    def lista_noticias(self):
        return self.assunto_atual().get("noticias", [])

    def quebra(self, txt, f, larg, max_linhas):
        """Quebra o texto em linhas que cabem em larg; corta com reticencias."""
        linhas, atual = [], ""
        for p in txt.split():
            teste = (atual + " " + p).strip()
            if f.size(teste)[0] <= larg:
                atual = teste
            else:
                if atual:
                    linhas.append(atual)
                atual = p
        if atual:
            linhas.append(atual)
        if len(linhas) > max_linhas:
            linhas = linhas[:max_linhas]
            ult = linhas[-1]
            while f.size(ult + "...")[0] > larg and len(ult) > 1:
                ult = ult[:-1]
            linhas[-1] = ult.rstrip() + "..."
        return linhas

    def hora_noticia(self, q):
        if not q:
            return ""
        lt = time.localtime(q)
        if lt[:3] == time.localtime()[:3]:
            return time.strftime("%H:%M", lt)
        return "%d/%d" % (lt.tm_mday, lt.tm_mon)

    def desenha_noticias(self, s):
        ns = self.lista_noticias()
        if not ns:
            self.escreve("Sem notícias ainda (sem internet?)", self.f_txt, CINZA, (W // 2, 160), "centro", s)
            return
        for b in self.botoes():
            if not b.chave.startswith("not:"):
                continue
            n = ns[int(b.chave[4:])]
            r = b.ret
            for k, linha in enumerate(self.quebra(n["titulo"], self.f_txt, r.w - 70, 2)):
                self.escreve(linha, self.f_txt, BRANCO, (r.x + 10, r.y + 2 + k * 17), sup=s)
            self.escreve(self.hora_noticia(n.get("quando")), self.f_peq, CINZA, (r.right - 10, r.y + 3), "dir", s)
        paginas = (len(ns) + NOT_POR_PAG - 1) // NOT_POR_PAG
        self.escreve("%d/%d · %s" % (self.pagina + 1, paginas, self.assunto_atual().get("fonte", "g1")),
                     self.f_peq, CINZA, (240, 245), "centro", s)

    def desenha_noticia(self, s):
        ns = self.lista_noticias()
        if not ns:
            return
        n = ns[self.not_sel % len(ns)]
        y = 84
        for linha in self.quebra(n["titulo"], self.f_med, 456, 3):
            self.escreve(linha, self.f_med, BRANCO, (12, y), sup=s)
            y += 20
        self.escreve(self.assunto_atual().get("fonte", "g1") + " · " + self.hora_noticia(n.get("quando")), self.f_peq_n, (120, 200, 245), (12, y + 2), sup=s)
        y += 22
        cabe = max(1, (224 - y) // 17)
        for linha in self.quebra(n.get("resumo") or "", self.f_txt, 456, cabe):
            self.escreve(linha, self.f_txt, (200, 210, 228), (12, y), sup=s)
            y += 17

    def avioes_velho(self):
        try:
            mt = os.path.getmtime(AVIOES_ARQ)
        except OSError:
            mt = None
        return mt, self.avioes_cache[0] != mt or self.avioes_cache[1] is None

    def prepara_avioes(self):
        """Mapa com os avioes (~3 s na placa): feito quando a tela esta parada, para abrir na hora."""
        mt, velho = self.avioes_velho()
        if velho:
            base = imagem(MAPA)
            total = 0
            if base is not None:
                base = base.copy()
                d = self.le_json(AVIOES_ARQ) if mt else None
                if d:
                    total = d.get("total", 0)
                    mw, mh = base.get_size()
                    cor = (250, 205, 70)
                    esc_y = mh / (MAPA_LAT_N - MAPA_LAT_S)
                    for lon, lat in d.get("pts", []):
                        x = int((lon / 10.0 + 180) * mw / 360.0)
                        y = int((MAPA_LAT_N - lat / 10.0) * esc_y)
                        if 0 <= x < mw and 0 <= y < mh:
                            base.fill(cor, (x, y, 1, 1))
                    self.avioes_cache = (mt, base, total, d.get("medido") or mt)
                else:
                    self.avioes_cache = (mt, base, 0, 0)
            else:
                self.avioes_cache = (mt, None, 0, 0)

    def desenha_avioes(self, s):
        if self.av_vista == "perto":
            self.desenha_perto(s)
            return
        self.prepara_avioes()
        base, total, medido = self.avioes_cache[1], self.avioes_cache[2], self.avioes_cache[3]
        if base is None:
            self.escreve("Mapa não encontrado", self.f_txt, CINZA, (W // 2, 140), "centro", s)
            return
        s.blit(base, (0, MAPA_Y))
        for b in self.botoes():                  # o mapa cobre a tela toda: botoes por cima
            self.desenha_botao(s, b)
        mw, mh = base.get_size()
        px = int((POA[0] + 180) * mw / 360.0)
        py = MAPA_Y + int((MAPA_LAT_N - POA[1]) * mh / (MAPA_LAT_N - MAPA_LAT_S))
        pygame.draw.circle(s, CIANO, (px, py), 3)
        pygame.draw.circle(s, CIANO, (px, py), 6, 1)
        self.escreve("LSA", self.f_peq_n, CIANO, (px + 9, py - 8), sup=s)
        if total:                 # no Pacifico sul, longe dos continentes
            n = "{:,}".format(total).replace(",", ".")
            self.escreve(n, self.f_gra, BRANCO, (12, 206), sup=s)
            self.escreve("aviões voando", self.f_peq_n, (200, 210, 228), (12, 234), sup=s)
            self.escreve("OpenSky " + time.strftime("%H:%M", time.localtime(medido)), self.f_peq, CINZA,
                         (12, 250), sup=s)
        else:
            self.escreve("Esperando a primeira leitura (até 15 min)...", self.f_txt, CINZA, (12, 236), sup=s)

    def desenha_perto(self, s):
        """Voos num raio de ~460 km de Porto Alegre (adsb.lol), com mapa do RS e lista dos mais perto."""
        try:
            with open(PERTO_ATIVO, "w"):
                pass                                  # pede consulta a cada 15 s enquanto a tela esta aberta
        except (IOError, OSError):
            pass
        if "mapa_rs" not in self.icones:
            self.icones["mapa_rs"] = imagem(MAPA_RS)
        mapa = self.icones["mapa_rs"]
        my = CORPO_Y + 2
        if mapa:
            s.blit(mapa, (0, my))
        mw, mh = (mapa.get_size() if mapa else (250, 190))

        def xy(lon, lat):
            return (int((lon - RS_LON_O) * mw / (RS_LON_L - RS_LON_O)),
                    my + int((RS_LAT_N - lat) * mh / (RS_LAT_N - RS_LAT_S)))
        ocupado = []                              # areas com texto: rotulo de aviao nao encavala

        def rotulo(txt, f, cor, x, y, forcar=False):
            r = pygame.Rect((x, y), f.size(txt)).inflate(4, 0)
            if r.right > mw:                      # nao cabe a direita: poe o texto antes do ponto
                x -= r.w + 10
                r.x -= r.w + 10
            if not forcar and r.collidelist(ocupado) >= 0:
                return False
            ocupado.append(r)
            self.escreve(txt, f, cor, (x, y), sup=s)
            return True
        for nome, lon, lat in CIDADES:
            x, y = xy(lon, lat)
            pygame.draw.circle(s, (120, 134, 160), (x, y), 2)
            rotulo(nome, self.f_peq, (120, 134, 160), x + 5, y - 7, True)
        px, py = xy(*POA)
        pygame.draw.circle(s, CIANO, (px, py), 3)
        pygame.draw.circle(s, CIANO, (px, py), 6, 1)
        rotulo("LSA", self.f_peq_n, CIANO, px - 30, py - 7, True)
        ocupado.append(pygame.Rect(px - 8, py - 8, 16, 16))
        d = self.le_json(AVIOES_PERTO_ARQ) or {}
        voos = d.get("voos", [])
        rotulos = 0
        for v in voos:
            x, y = xy(v["lon"], v["lat"])
            if not (0 <= x < mw and my <= y < my + mh):
                continue
            cor = (130, 140, 160) if v.get("chao") else AMARELO
            a = math.radians(v.get("rumo") or 0)
            ca, sa = math.cos(a), math.sin(a)
            pts = [(x + int(round(dx * ca - dy * sa)), y + int(round(dx * sa + dy * ca)))
                   for dx, dy in ((0, -6), (4, 5), (0, 2), (-4, 5))]
            pygame.draw.polygon(s, cor, pts)
            if not v.get("chao") and rotulos < 4 and v.get("voo"):
                if rotulo(v["voo"], self.f_peq, (230, 210, 140), x + 7, y - 2):
                    rotulos += 1
        # lista dos mais perto
        x0 = 258
        no_ar = [v for v in voos if not v.get("chao")]
        self.escreve("%d voos perto" % len(no_ar), self.f_med, BRANCO, (x0, 82), sup=s)
        idade = time.time() - d.get("atualizado", 0)
        if d and idade < 60:
            pygame.draw.circle(s, VERDE, (W - 16, 92), 4)
            self.escreve("ao vivo", self.f_peq, VERDE, (W - 24, 85), "dir", s)
        elif d:
            self.escreve(time.strftime("%H:%M", time.localtime(d["atualizado"])), self.f_peq, CINZA,
                         (W - 10, 85), "dir", s)
        if not voos:
            self.escreve("sem dados ainda" if not d else "nenhum voo agora", self.f_txt, CINZA, (x0, 120), sup=s)
        for i, v in enumerate(no_ar[:4]):
            y = 108 + i * 31
            self.escreve(v.get("voo") or "?", self.f_peq_n, BRANCO, (x0, y), sup=s)
            if v.get("tipo"):
                self.escreve(v["tipo"], self.f_peq, CINZA, (x0 + 70, y), sup=s)
            alt = v.get("alt_m")
            if alt is not None:
                txt = ("%.1f km" % (alt / 1000.0)).replace(".", ",") if alt >= 1000 else "%d m" % alt
                self.escreve(txt, self.f_peq_n, AMARELO, (W - 10, y), "dir", s)
            info = []
            if v.get("kmh"):
                info.append("%d km/h" % v["kmh"])
            if v.get("dist_km") is not None:
                info.append("a %d km" % v["dist_km"])
            self.escreve(" · ".join(info), self.f_peq, (150, 164, 192), (x0, y + 14), sup=s)

    def f1_dados(self):
        """Dados da F1 (relidos so quando o arquivo muda)."""
        try:
            mt = os.path.getmtime(F1_ARQ)
        except OSError:
            return {}
        if self.f1_cache[0] != mt:
            self.f1_cache = (mt, self.le_json(F1_ARQ) or {})
        return self.f1_cache[1]

    def f1_contagem_segundos(self):
        """Ultima hora antes da largada: a contagem mostra segundos (redesenha todo segundo)."""
        p = self.f1_dados().get("proxima") or {}
        return 0 < (p.get("inicio") or 0) - time.time() < 3600

    def quando_txt(self, t):
        if not t:
            return "—"
        lt = time.localtime(t)
        return "%s %d/%d · %s" % (DIAS[lt.tm_wday], lt.tm_mday, lt.tm_mon, time.strftime("%H:%M", lt))

    def cartao(self, s, r, cor):
        ret_gradiente(s, r, (28, 42, 70), (16, 24, 42), 12)
        ret_arredondado(s, mistura((40, 60, 96), cor, 0.5), r, 12, 1)
        s.fill(cor, (r.x + 12, r.y, r.w - 24, 3))

    def cabe(self, txt, fontes, larg):
        """Primeira fonte em que o texto cabe; se nenhuma, corta com reticencias na ultima."""
        for f in fontes:
            if f.size(txt)[0] <= larg:
                return txt, f
        f = fontes[-1]
        while f.size(txt + "...")[0] > larg and len(txt) > 1:
            txt = txt[:-1]
        return txt.rstrip() + "...", f

    def desenho_pista(self, pista, w, h, cor):
        """Tracado da pista (lista de pontos ja projetados) numa Surface w x h; fica em cache."""
        k = ("pista", pista.get("nome"), w, h, cor)
        if k in self.icones:
            return self.icones[k]
        pts = pista.get("pts") or []
        sup = pygame.Surface((w, h))
        sup.set_colorkey((0, 0, 0))
        if len(pts) > 2:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            x0, y0 = min(xs), min(ys)
            larg, alt = max(1e-9, max(xs) - x0), max(1e-9, max(ys) - y0)
            esc = min((w - 10) / larg, (h - 10) / alt)
            dx, dy = (w - larg * esc) / 2, (h - alt * esc) / 2
            tela = [(int(dx + (x - x0) * esc), int(dy + (y - y0) * esc)) for x, y in pts]
            fechada = abs(tela[0][0] - tela[-1][0]) + abs(tela[0][1] - tela[-1][1]) < 12
            pygame.draw.lines(sup, mistura((16, 24, 42), cor, 0.45), fechada, tela, 6)     # brilho
            for p in tela:
                pygame.draw.circle(sup, mistura((16, 24, 42), cor, 0.45), p, 3)
            pygame.draw.lines(sup, (235, 240, 248), fechada, tela, 2)
            lx, ly = tela[0]                                                         # largada
            for i in range(2):
                for j in range(2):
                    sup.fill((255, 255, 255) if (i + j) % 2 == 0 else (30, 30, 30), (lx - 3 + i * 3, ly - 3 + j * 3, 3, 3))
        self.icones[k] = sup
        return sup

    def desenha_f1(self, s):
        d = self.f1_dados()
        if not d:
            self.escreve("Sem dados da F1 ainda (sem internet?)", self.f_txt, CINZA, (W // 2, 140), "centro", s)
            return
        agora = time.time()
        # proxima corrida: contagem regressiva + tracado da pista
        r = pygame.Rect(10, 84, 292, 140)
        self.cartao(s, r, F1_VERMELHO)
        p = d.get("proxima")
        col = 178                                     # largura da coluna de texto (a pista fica a direita)
        if not p:
            self.escreve("Temporada %s encerrada" % d.get("temporada", ""), self.f_med, BRANCO, (r.x + 12, r.y + 14), sup=s)
            self.escreve("até a próxima!", self.f_txt, CINZA, (r.x + 12, r.y + 40), sup=s)
        else:
            self.escreve("PRÓXIMA · %d/%d" % (p["rodada"], d.get("total", 0)), self.f_peq_n, (255, 120, 110),
                         (r.x + 12, r.y + 9), sup=s)
            nome, f = self.cabe(p["nome"], (self.f_med, self.f_txt), col)
            self.escreve(nome, f, BRANCO, (r.x + 12, r.y + 25), sup=s)
            local = p.get("cidade", "")
            if p.get("pais") and p["pais"] != local and p["pais"] not in p["nome"]:
                local += ", " + p["pais"]
            self.escreve(self.cabe(local, (self.f_peq,), col)[0], self.f_peq, CINZA, (r.x + 12, r.y + 46), sup=s)
            falta = (p.get("inicio") or 0) - agora
            if falta <= 0:
                sl = self.texto("AO VIVO", self.f_peq_n, (255, 255, 255))
                caixa = pygame.Rect(r.x + 12, r.y + 68, sl.get_width() + 14, 20)
                ret_arredondado(s, F1_VERMELHO, caixa, 10)
                s.blit(sl, (caixa.x + 7, caixa.y + 3))
            else:
                dd, resto = divmod(int(falta), 86400)
                hh, resto = divmod(resto, 3600)
                mm, ss = divmod(resto, 60)
                txt = ("%dd %02dh %02dm" % (dd, hh, mm)) if dd else (("%dh %02dm" % (hh, mm)) if hh else
                                                                     "%02d:%02d" % (mm, ss))
                self.escreve(txt, self.f_gra, BRANCO, (r.x + 12, r.y + 62), sup=s)
            self.escreve("Corrida  " + self.quando_txt(p.get("inicio")), self.f_peq, (200, 210, 228),
                         (r.x + 12, r.y + 98), sup=s)
            self.escreve("Classif.  " + self.quando_txt(p.get("quali")), self.f_peq, (150, 164, 192),
                         (r.x + 12, r.y + 115), sup=s)
            pista = p.get("pista")
            if pista:
                caixa = pygame.Rect(r.right - 106, r.y + 10, 98, 96)
                s.blit(self.desenho_pista(pista, caixa.w, caixa.h, F1_VERMELHO), caixa.topleft)
                if pista.get("metros"):
                    self.escreve(("%.3f km" % (pista["metros"] / 1000.0)).replace(".", ","), self.f_peq_n,
                                 (200, 210, 228), (caixa.centerx, r.y + 108), "centro", s)
                self.escreve("por volta", self.f_peq, (130, 144, 170), (caixa.centerx, r.y + 122), "centro", s)
        # ultimo resultado (podio)
        r = pygame.Rect(310, 84, 160, 140)
        self.cartao(s, r, (90, 104, 130))
        u = d.get("ultima")
        if not u:
            return
        self.escreve(self.cabe("ÚLTIMA · " + u["nome"], (self.f_peq_n,), r.w - 20)[0], self.f_peq_n,
                     (170, 186, 214), (r.x + 10, r.y + 9), sup=s)
        for i, x in enumerate((u.get("resultado") or [])[:3]):
            y = r.y + 30 + i * 36
            cor = F1_CORES.get(x.get("equipe"), CINZA)
            caixa = pygame.Rect(r.x + 10, y + 2, 22, 28)
            ret_arredondado(s, cor, caixa, 5)
            self.escreve(str(x["pos"]), self.f_med, (12, 18, 34), (caixa.centerx, caixa.y + 4), "centro", s)
            nome, f = self.cabe(x.get("sobrenome", x.get("code", "")), (self.f_med, self.f_txt), r.w - 50)
            self.escreve(nome, f, BRANCO, (r.x + 40, y), sup=s)
            tempo = x.get("tempo", "")
            if i == 0 and len(tempo) > 9:
                tempo = tempo[:-4]                          # 1:23:58.209 -> 1:23:58
            info = self.cabe("%s · %s" % (x.get("equipe_nome", "").replace(" F1 Team", ""), tempo),
                             (self.f_peq,), r.w - 50)[0]
            self.escreve(info, self.f_peq, CINZA, (r.x + 40, y + 18), sup=s)

    def desenha_f1tab(self, s):
        d = self.f1_dados()
        lista = d.get("pilotos" if self.f1_tab == "pilotos" else "equipes") or []
        if not lista:
            self.escreve("Sem classificação ainda", self.f_txt, CINZA, (W // 2, 140), "centro", s)
            return
        for i, x in enumerate(lista[:12]):
            col, lin = i // 6, i % 6
            x0, y = 10 + col * 234, 86 + lin * 24
            cor = F1_CORES.get(x.get("equipe") or x.get("id"), CINZA)
            if lin % 2 == 0:
                s.fill((18, 27, 46), (x0, y - 2, 226, 22))
            self.escreve("%d" % x["pos"], self.f_peq_n, (170, 186, 214), (x0 + 18, y + 1), "dir", s)
            s.fill(cor, (x0 + 24, y + 1, 4, 16))
            nome = x.get("sobrenome") or x.get("nome", "")
            self.escreve(nome, self.f_txt, BRANCO, (x0 + 34, y), sup=s)
            pts = x.get("pontos", "0")
            try:
                pts = "%g" % float(pts)
            except ValueError:
                pass
            self.escreve(pts, self.f_peq_n, (255, 205, 120) if x["pos"] == 1 else (200, 210, 228),
                         (x0 + 220, y + 1), "dir", s)

    def onibus_dados(self):
        try:
            mt = os.path.getmtime(ONIBUS_ARQ)
        except OSError:
            return {}
        if self.onibus_cache[0] != mt:
            self.onibus_cache = (mt, self.le_json(ONIBUS_ARQ) or {})
        return self.onibus_cache[1]

    def tipo_dia(self, t):
        lt = time.localtime(t)
        if (lt.tm_mday, lt.tm_mon) in FERIADOS:
            return "FERIADO"
        return "SABADO" if lt.tm_wday == 5 else ("DOMINGO" if lt.tm_wday == 6 else "DIAUTIL")

    def proximos_onibus(self, parada, agora, n=None, janela=240):
        """Proximas passagens (minutos a partir de agora): hoje, madrugada da tabela de ontem e amanha."""
        lt = time.localtime(agora)
        ag = lt.tm_hour * 60 + lt.tm_min + lt.tm_sec / 60.0
        dias = parada.get("dias", {})
        cand = []
        for desloc, t in ((-1440, agora - 86400), (0, agora), (1440, agora + 86400)):
            for m, linha, nome in dias.get(self.tipo_dia(t), []):
                falta = m + desloc - ag
                if -0.5 <= falta < janela:
                    cand.append((falta, linha, nome))
        cand.sort()
        return cand[:n] if n else cand

    def selo_linha(self, s, linha, x, y, f, alt):
        """Selo colorido com o numero da linha (laranja = transversal). Devolve a largura."""
        cor = LARANJA if linha.startswith("T") else (120, 200, 245)
        sl = self.texto(linha, f, (12, 18, 34))
        caixa = pygame.Rect(x, y, max(alt * 2, sl.get_width() + 12), alt)
        ret_arredondado(s, cor, caixa, 6)
        s.blit(sl, (caixa.centerx - sl.get_width() // 2, caixa.centery - sl.get_height() // 2))
        return caixa.w

    def falta_txt(self, falta, agora):
        if falta < 1:
            return "agora"
        if falta < 60:
            return "%d min" % int(falta)
        quando = agora + falta * 60
        hora = time.strftime("%H:%M", time.localtime(quando))
        if time.localtime(quando)[:3] != time.localtime(agora)[:3]:
            return "amanhã " + hora
        return hora

    def desenha_onibus(self, s):
        d = self.onibus_dados()
        if not d:
            self.escreve("Baixando a tabela da EPTC (uns 5 min)...", self.f_txt, CINZA, (W // 2, 140), "centro", s)
            return
        agora = time.time()
        ouro = (255, 205, 90)
        for i, lado in enumerate(("centro", "bairro")):
            p = d.get("paradas", {}).get(lado)
            r = pygame.Rect(10 + i * 234, 84, 226, 140)
            cor_lado = CIANO if lado == "centro" else VERDE
            self.cartao(s, r, cor_lado)
            if not p:
                continue
            self.escreve(("→ " + p.get("sentido", "")).upper(), self.f_peq_n, cor_lado, (r.x + 12, r.y + 8), sup=s)
            todos = self.proximos_onibus(p, agora)
            favs = self.proximos_onibus(p, agora, janela=1440)     # favoritos: mesmo que so amanha cedo
            # favoritos (T1 e T13): sempre em cima, com os dois proximos horarios
            y = r.y + 26
            for fav in ONIBUS_FAVORITOS:
                faltas = [f for f, l, n in favs if l == fav][:2]
                faixa = pygame.Rect(r.x + 6, y, r.w - 12, 28)
                ret_arredondado(s, (44, 40, 30), faixa, 7)
                ret_arredondado(s, (110, 92, 40), faixa, 7, 1)
                self.selo_linha(s, fav, faixa.x + 6, faixa.y + 3, self.f_med, 22)
                if not faltas:
                    self.escreve("sem horário hoje", self.f_peq, CINZA, (faixa.right - 8, faixa.y + 7), "dir", s)
                else:
                    t1 = self.falta_txt(faltas[0], agora)
                    self.escreve(t1, self.f_med, VERDE if faltas[0] < 1 else ouro, (faixa.x + 58, faixa.y + 5), sup=s)
                    livre = faixa.right - 8 - (faixa.x + 58 + self.f_med.size(t1)[0] + 10)
                    if len(faltas) > 1:                       # o seguinte, se couber
                        t2 = self.falta_txt(faltas[1], agora).replace("amanhã ", "")
                        for txt in ("depois " + t2, t2):
                            if self.f_peq.size(txt)[0] <= livre:
                                self.escreve(txt, self.f_peq, (190, 176, 140), (faixa.right - 8, faixa.y + 8), "dir", s)
                                break
                y += 31
            s.fill((40, 58, 92), (r.x + 12, r.y + 90, r.w - 24, 1))
            # outras linhas: as 2 proximas, agrupadas
            grupos = []
            for f, l, n in todos:
                if l in ONIBUS_FAVORITOS:
                    continue
                g = next((x for x in grupos if x[0] == l), None)
                if g is None:
                    if len(grupos) == 2:
                        continue
                    g = [l, []]
                    grupos.append(g)
                if len(g[1]) < 3:
                    g[1].append(f)
            for k, (l, faltas) in enumerate(grupos):
                y = r.y + 97 + k * 19
                self.selo_linha(s, l, r.x + 12, y, self.f_peq_n, 16)
                x = r.x + 60
                for f in faltas:
                    self.escreve(self.falta_txt(f, agora), self.f_peq_n, (190, 200, 220), (x, y + 1), sup=s)
                    x += 52
        self.escreve("Paradão da PUC · Av. Ipiranga", self.f_peq_n, (150, 164, 192), (W - 12, 234), "dir", s)
        tipo = {"DIAUTIL": "dia útil", "SABADO": "sábado", "DOMINGO": "domingo", "FERIADO": "feriado"}[self.tipo_dia(agora)]
        self.escreve("previsto pela tabela da EPTC (%s)" % tipo, self.f_peq, (110, 124, 150), (W - 12, 251), "dir", s)

    def desenha_cotacao(self, s):
        d = self.le_json(COTACAO_ARQ)
        moedas = dict((m["codigo"], m) for m in (d or {}).get("moedas", []))
        if not moedas:
            self.escreve("Sem cotação ainda (sem internet?)", self.f_txt, CINZA, (W // 2, 140), "centro", s)
            return
        hoje = time.localtime()[:3]
        for b in self.botoes()[:3]:
            c = b.chave[6:]
            m = moedas.get(c)
            r = b.ret
            if c == self.moeda_sel:
                ret_arredondado(s, CIANO, r, 10, 1)
            if not m:
                continue
            self.escreve(m["nome"], self.f_med, BRANCO, (r.x + 10, r.y + 4), sup=s)
            self.escreve(brl(m.get("valor")), self.f_med, BRANCO, (r.right - 10, r.y + 4), "dir", s)
            v = m.get("variacao")
            if v is not None:
                cor = VERDE if v >= 0 else VERMELHO
                x, y = r.x + 14, r.y + 30
                if v >= 0:
                    pygame.draw.polygon(s, cor, [(x - 4, y + 3), (x + 4, y + 3), (x, y - 3)])
                else:
                    pygame.draw.polygon(s, cor, [(x - 4, y - 3), (x + 4, y - 3), (x, y + 3)])
                txt = ("%+.2f%%" % v).replace(".", ",")
                self.escreve(txt, self.f_peq_n, cor, (x + 8, r.y + 23), sup=s)
                q = m.get("quando")
                quando = "hoje" if q and time.localtime(q)[:3] == hoje else (
                    "em " + DIAS[time.localtime(q).tm_wday] if q else "")
                self.escreve(quando, self.f_peq, CINZA, (r.right - 10, r.y + 23), "dir", s)
        # grafico 30 dias da moeda escolhida
        m = moedas.get(self.moeda_sel) or {}
        g = pygame.Rect(214, 84, 256, 182)
        ret_arredondado(s, (12, 18, 34), g, 10)
        self.escreve(m.get("nome", ""), self.f_peq_n, (170, 186, 214), (g.x + 10, g.y + 6), sup=s)
        serie = [p for p in m.get("serie", []) if p[1]]
        if len(serie) < 2:
            self.escreve("sem histórico ainda", self.f_peq, CINZA, g.center, "centro", s)
            return
        vals = [p[1] for p in serie]
        lo, hi = min(vals), max(vals)
        if hi - lo < 1e-9:
            hi = lo + 1
        area = pygame.Rect(g.x + 10, g.y + 28, g.w - 20, g.h - 70)
        t0, t1 = serie[0][0], serie[-1][0]
        pts = [(area.x + int(area.w * (t - t0) / float(max(1, t1 - t0))),
                area.bottom - int(area.h * (v - lo) / (hi - lo))) for t, v in serie]
        cor = VERDE if vals[-1] >= vals[0] else VERMELHO
        for frac in (0.0, 0.5, 1.0):                       # grade fraca
            y = area.bottom - int(area.h * frac)
            pygame.draw.line(s, (26, 36, 58), (area.x, y), (area.right, y))
        pygame.draw.polygon(s, mistura((12, 18, 34), cor, 0.18),
                            pts + [(pts[-1][0], area.bottom), (pts[0][0], area.bottom)])
        pygame.draw.lines(s, cor, False, pts, 2)
        pygame.draw.circle(s, BRANCO, pts[-1], 3)
        self.escreve("máx " + brl(hi), self.f_peq, CINZA, (g.right - 10, g.y + 6), "dir", s)
        self.escreve("mín " + brl(lo), self.f_peq, CINZA, (g.right - 10, area.bottom + 6), "dir", s)
        var30 = (vals[-1] / vals[0] - 1) * 100
        self.escreve(("%+.1f%% em 30 dias" % var30).replace(".", ","), self.f_peq_n, cor,
                     (g.x + 10, area.bottom + 6), sup=s)
        a, b = time.localtime(t0), time.localtime(t1)
        self.escreve("%d/%d" % (a.tm_mday, a.tm_mon), self.f_peq, (110, 124, 150), (g.x + 10, g.bottom - 18), sup=s)
        self.escreve("%d/%d" % (b.tm_mday, b.tm_mon), self.f_peq, (110, 124, 150), (g.right - 10, g.bottom - 18),
                     "dir", s)

    def desenha_internet(self, s):
        d = self.le_json(VELOCIDADE_ARQ)
        med = (d or {}).get("medidas", [])
        if not med:
            self.escreve("Primeira medição em alguns minutos...", self.f_txt, CINZA, (W // 2, 140), "centro", s)
            return
        ult = med[-1]
        if ult.get("mbps"):
            self.escreve("%.1f" % ult["mbps"], self.f_temp_peq(), BRANCO, (16, 80), sup=s)
            self.escreve("Mbit/s", self.f_med, (170, 186, 214), (16, 124), sup=s)
        else:
            self.escreve("sem internet", self.f_gra, VERMELHO, (16, 90), sup=s)
        if ult.get("ping"):
            self.escreve("ping %d ms" % round(ult["ping"]), self.f_med, (170, 186, 214), (16, 148), sup=s)
        self.escreve("medido às " + time.strftime("%H:%M", time.localtime(ult["t"])), self.f_peq, CINZA,
                     (16, 172), sup=s)
        self.escreve("máx. da placa ~13", self.f_peq, (110, 124, 150), (16, 190), sup=s)
        # grafico das ultimas 24 medicoes
        g = pygame.Rect(150, 86, 318, 120)
        ret_arredondado(s, (12, 18, 34), g, 8)
        ult24 = med[-24:]
        maximo = max([m["mbps"] or 0 for m in ult24] + [1]) * 1.15
        bw = (g.w - 16) // 24
        for i, m in enumerate(ult24):
            x = g.x + 8 + i * bw
            if m.get("mbps"):
                h = max(2, int((g.h - 26) * m["mbps"] / maximo))
                s.fill((90, 200, 255), (x, g.bottom - 16 - h, bw - 3, h))
            else:
                s.fill(VERMELHO, (x, g.bottom - 22, bw - 3, 6))
        primeiro = time.localtime(ult24[0]["t"])
        self.escreve(time.strftime("%H:%M", primeiro), self.f_peq, CINZA, (g.x + 8, g.bottom - 15), sup=s)
        self.escreve("agora", self.f_peq, CINZA, (g.right - 8, g.bottom - 15), "dir", s)
        self.escreve("%.0f" % (maximo / 1.15), self.f_peq, CINZA, (g.x + 6, g.y + 3), sup=s)

    # ---- Wi-Fi
    def wifi_mod(self):
        if not hasattr(self, "_wifi"):
            try:
                import lsa_wifi
                self._wifi = lsa_wifi
            except Exception as ex:
                print("sem lsa_wifi:", ex, file=sys.stderr)
                self._wifi = None
        return self._wifi

    def wifi_thread(self, f):
        import threading
        t = threading.Thread(target=f)
        t.daemon = True
        t.start()

    def wifi_buscar(self):
        w = self.wifi_mod()
        if not w:
            self.wifi_msg, self.wifi_msg_cor = "Wi-Fi indisponível", VERMELHO
            return
        if self.wifi_buscando:
            return
        self.wifi_buscando = True
        self.wifi_ver += 1

        def roda():
            try:
                redes = w.busca()
                if redes is None:
                    redes = []
                    self.wifi_msg, self.wifi_msg_cor = "Adaptador Wi-Fi não encontrado (USB)", LARANJA
                elif self.wifi_msg.startswith("Adaptador"):
                    self.wifi_msg = ""
                self.wifi_salvas, self.wifi_st = w.salvas(), w.status()
                self.wifi_redes = redes
                n = max(1, (len(redes) + WIFI_POR_PAG - 1) // WIFI_POR_PAG)
                if self.pagina >= n:
                    self.pagina = 0
            except Exception as ex:
                self.wifi_msg, self.wifi_msg_cor = "Erro na busca: %s" % ex, VERMELHO
            self.wifi_busca_em = self.wifi_st_em = time.time()
            self.wifi_buscando = False
            self.wifi_ver += 1
        self.wifi_thread(roda)

    def wifi_atualiza(self, agora):
        """Com a tela Wi-Fi aberta: busca de novo a cada 30 s e confere o status a cada 5 s."""
        if self.wifi_buscando or self.wifi_conectando:
            return
        if agora - self.wifi_busca_em > 30:
            self.wifi_buscar()
        elif agora - self.wifi_st_em > 5:
            self.wifi_st_em = agora
            w = self.wifi_mod()

            def roda():
                st = w.status()
                if st != self.wifi_st:
                    self.wifi_st = st
                    self.wifi_ver += 1
            if w:
                self.wifi_thread(roda)

    def wifi_conectar(self, rede, senha=None):
        w = self.wifi_mod()
        if not w or self.wifi_conectando:
            return
        self.wifi_conectando = True
        self.wifi_msg, self.wifi_msg_cor = "Conectando em %s..." % rede["nome"], AMARELO
        self.wifi_ver += 1

        def avisa(m):
            self.wifi_msg = m
            self.wifi_ver += 1

        def roda():
            try:
                ok, msg = w.conecta(rede["nome"], senha, rede["tipo"], avisa)
            except Exception as ex:
                ok, msg = False, "Erro: %s" % ex
            if not ok and senha is None and rede["tipo"] in ("wpa", "wep"):
                self.wifi_falhou.add(rede["nome"])          # proximo toque pede a senha
                msg += " Toque de novo para digitar a senha."
            try:
                self.wifi_salvas, self.wifi_st = w.salvas(), w.status()
            except Exception:
                pass
            self.wifi_msg, self.wifi_msg_cor = msg, (VERDE if ok else VERMELHO)
            self.wifi_conectando = False
            self.wifi_st_em = time.time()
            self.wifi_ver += 1
            self.ip_em = 0                                   # Sistema mostra o IP novo na hora
            if ok and self.hw:
                try:
                    self.hw.toca([(1568, 0.07), (2093, 0.1)])
                except Exception:
                    pass
        self.wifi_thread(roda)

    def wifi_escolhe(self, i):
        if i >= len(self.wifi_redes):
            return
        rede = self.wifi_redes[i]
        nome = rede["nome"]
        if self.wifi_conectando:
            return
        if rede["tipo"] == "empresa":
            self.wifi_msg, self.wifi_msg_cor = "%s pede usuário e senha (não suportado)" % nome, LARANJA
        elif self.wifi_st.get("estado") == "COMPLETED" and self.wifi_st.get("rede") == nome:
            self.wifi_msg, self.wifi_msg_cor = "Já está conectado em %s" % nome, VERDE
        elif rede["tipo"] == "aberta" or (nome in self.wifi_salvas and nome not in self.wifi_falhou):
            self.wifi_conectar(rede)
        else:
            self.wifi_alvo = rede
            self.wifi_senha = self.wifi_aviso_senha = ""
            self.wifi_maiusc = self.wifi_simb = self.wifi_mostra = False
            self.modo = "wifisenha"

    def sinal_wifi(self, s, x, base, sinal):
        acesas = 1 + min(3, sinal // 26)
        for i in range(4):
            h = 4 + i * 3
            s.fill(CIANO if i < acesas else (50, 64, 90), (x + i * 6, base - h, 4, h))

    def cadeado(self, s, x, y, cor):
        s.fill(cor, (x, y + 6, 11, 8))
        pygame.draw.lines(s, cor, False, [(x + 2, y + 6), (x + 2, y + 2), (x + 4, y), (x + 7, y),
                                          (x + 9, y + 2), (x + 9, y + 6)], 2)

    def desenha_wifi(self, s):
        st = self.wifi_st
        if self.wifi_msg:
            txt, cor = self.wifi_msg, self.wifi_msg_cor
        elif st.get("estado") == "COMPLETED":
            txt = "Conectado em %s" % st.get("rede", "")
            if st.get("ip"):
                txt += " · " + st["ip"]
            cor = VERDE
        elif st:
            txt, cor = "Desconectado", LARANJA
        else:
            txt, cor = "", CINZA
        while txt and self.f_txt.size(txt)[0] > 380:
            txt = txt[:-2] + "…" if not txt.endswith("…") else txt[:-3] + "…"
        self.escreve(txt, self.f_txt, cor, (12, 82), sup=s)
        if self.wifi_buscando:
            self.escreve("procurando…", self.f_peq, CINZA, (468, 84), "dir", s)
        n = len(self.wifi_redes)
        if n > WIFI_POR_PAG:
            npag = (n + WIFI_POR_PAG - 1) // WIFI_POR_PAG
            self.escreve("%d/%d" % (self.pagina + 1, npag), self.f_peq, CINZA, (316, 244), "dir", s)
        if not n:
            if self.wifi_buscando:
                vazio = "Procurando redes..."
            elif self.wifi_msg.startswith("Adaptador"):
                vazio = "Ligue o adaptador Wi-Fi no USB e toque em Procurar"
            else:
                vazio = "Nenhuma rede encontrada"
            self.escreve(vazio, self.f_med, CINZA, (W // 2, 150), "centro", s)
            return
        pag = self.wifi_redes[self.pagina * WIFI_POR_PAG:(self.pagina + 1) * WIFI_POR_PAG]
        for i, r in enumerate(pag):
            y = 102 + i * 31
            self.sinal_wifi(s, 22, y + 22, r["sinal"])
            nome = r["nome"]
            while self.f_med.size(nome)[0] > 270:
                nome = nome[:-2] + "…" if not nome.endswith("…") else nome[:-3] + "…"
            conectada = st.get("estado") == "COMPLETED" and st.get("rede") == r["nome"]
            self.escreve(nome, self.f_med, VERDE if conectada else BRANCO, (52, y + 5), sup=s)
            if conectada:
                rot, cor = "conectada", VERDE
            elif r["tipo"] == "empresa":
                rot, cor = "usuário e senha", (110, 124, 150)
            elif r["nome"] in self.wifi_salvas:
                rot, cor = "salva", CIANO
            elif r["tipo"] == "aberta":
                rot, cor = "aberta", CINZA
            else:
                rot, cor = "", CINZA
            self.escreve(rot, self.f_peq, cor, (436, y + 8), "dir", s)
            if r["tipo"] != "aberta":
                self.cadeado(s, 446, y + 7, (150, 165, 190))

    def desenha_wifisenha(self, s):
        alvo = self.wifi_alvo or {"nome": "?"}
        self.escreve("Rede: ", self.f_peq, CINZA, (8, 82), sup=s)
        self.escreve(alvo["nome"], self.f_peq_n, BRANCO, (8 + self.f_peq.size("Rede: ")[0], 82), sup=s)
        if self.wifi_aviso_senha:
            self.escreve(self.wifi_aviso_senha, self.f_peq, LARANJA, (472, 82), "dir", s)
        caixa = pygame.Rect(5, 98, 470, 32)
        ret_arredondado(s, (8, 14, 28), caixa, 8)
        ret_arredondado(s, (40, 60, 96), caixa, 8, 1)
        txt = self.wifi_senha if self.wifi_mostra else "•" * len(self.wifi_senha)
        while txt and self.f_med.size(txt)[0] > 448:
            txt = txt[1:]
        x = caixa.x + 10
        if txt:
            x += self.escreve(txt, self.f_med, BRANCO, (x, caixa.y + 7), sup=s)
        else:
            self.escreve("digite a senha", self.f_med, (90, 104, 130), (x + 4, caixa.y + 7), sup=s)
        if int(time.time() * 2) % 2 == 0:
            s.fill(CIANO, (x + 1, caixa.y + 7, 2, 18))

    def f_temp_peq(self):
        if not hasattr(self, "_f_vel"):
            self._f_vel = fonte(44, True)
        return self._f_vel

    def desenha_morse(self, s):
        caixa = pygame.Rect(5, 82, 470, 42)
        ret_arredondado(s, (8, 14, 28), caixa, 8)
        ret_arredondado(s, (8, 14, 28), caixa, 8)
        ret_arredondado(s, (40, 60, 96), caixa, 8, 1)
        txt = self.morse_txt or ""
        x = caixa.x + 10
        for i, c in enumerate(txt):
            cor = LARANJA if i == self.morse_pos else BRANCO
            x += self.escreve(c if c != " " else " ", self.f_med, cor, (x, caixa.y + 3), sup=s)
        if not self.morse_tocando and int(time.time() * 2) % 2 == 0:
            s.fill(CIANO, (x + 1, caixa.y + 5, 2, 17))
        codigo = self.placa_mod.em_morse(txt) if self.hw else ""
        # pontos e tracos maiores e espacados (legiveis na tela pequena)
        codigo = codigo.replace(" / ", "   /   ")
        codigo = "".join(("•" if c == "." else "–") + "\u2009" if c in ".-" else c + "  " if c == " " else c
                         for c in codigo)
        while codigo and self.f_med.size(codigo)[0] > 450:      # corta pela largura real
            codigo = codigo[:-3] + "…" if not codigo.endswith("…") else codigo[:-4] + "…"
        self.escreve(codigo or "digite uma palavra", self.f_med, (120, 200, 245) if codigo else CINZA,
                     (caixa.x + 10, caixa.y + 21), sup=s)

    def toca_morse(self):
        """Toca em outra thread (o buzzer so precisa de ioctl + sleep); a tela acompanha morse_pos."""
        if self.morse_tocando:
            self.morse_parar = True
            return
        if not self.hw or not self.morse_txt.strip():
            return
        import threading

        def aviso(i, simbolo):
            self.morse_pos = i

        def roda():
            self.hw.morse(self.morse_txt, aviso=aviso, parar=lambda: self.morse_parar)
            self.morse_tocando = False
            self.morse_pos = -1

        self.morse_parar = False
        self.morse_tocando = True
        t = threading.Thread(target=roda)
        t.daemon = True
        t.start()

    def bip(self):
        if self.hw:
            self.hw.tick()

    def relogio_foto(self, sup):
        """Hora em branco por cima da foto (galeria em tela cheia)."""
        agora = time.time()
        if agora > RELOGIO_OK:
            lt = time.localtime(agora)
            self.escreve(time.strftime("%H:%M", lt), self.f_gra, BRANCO, (W - 14, 8), "dir", sup)
            data = "%s, %d %s" % (DIAS[lt.tm_wday], lt.tm_mday, MESES[lt.tm_mon - 1])
            self.escreve(data, self.f_peq, (215, 225, 240), (W - 14, 38), "dir", sup)

    def sombra_topo(self):
        """Degrade escuro no alto da foto para o texto branco aparecer."""
        if getattr(self, "_sombra", None) is None:
            alt = 70
            self._sombra = pygame.Surface((W, alt), pygame.SRCALPHA, 32)
            for y in range(alt):
                self._sombra.fill((0, 0, 0, int(170 * (1 - y / float(alt)) ** 1.5)), (0, y, W, 1))
            self.logo_branco = None
            logo = imagem(LOGO, True)
            if logo:
                lw, lh = logo.get_size()
                self.logo_branco = pygame.transform.smoothscale(logo, (lw * 24 // lh, 24))
                self.logo_branco.fill((255, 255, 255), None, pygame.BLEND_RGB_MAX)
        return self._sombra

    def desenha_galeria(self, s):
        arq, titulo, sub = GALERIA[self.pagina % len(GALERIA)]
        foto = imagem(os.path.join(GALERIA_DIR, arq))
        if foto:
            s.blit(foto, (0, 0))
        else:
            s.fill((20, 30, 50))
            self.escreve("(foto não encontrada)", self.f_txt, CINZA, (W // 2, 140), "centro", s)
        s.blit(self.sombra_topo(), (0, 0))
        x = 14
        if self.logo_branco:
            s.blit(self.logo_branco, (x, 10))
            x += self.logo_branco.get_width() + 10
        self.escreve("Robôs do LSA", self.f_med, BRANCO, (x, 13), sup=s)
        # faixa escura com a legenda
        faixa = pygame.Surface((W, 52))
        faixa.fill((4, 8, 18))
        faixa.set_alpha(185)
        s.blit(faixa, (0, H - 52))
        self.escreve(titulo, self.f_med, BRANCO, (16, H - 46), sup=s)
        self.escreve(sub, self.f_peq, (200, 212, 232), (16, H - 24), sup=s)
        n = len(GALERIA)
        for i in range(n):
            x = 352 - (n - 1 - i) * 12
            pygame.draw.circle(s, BRANCO if i == self.pagina % n else (90, 104, 130), (x, H - 26), 3)

    def desenha_sobre(self, s):
        y = 84
        for linha in SOBRE_TXT:
            self.escreve(linha, self.f_txt, BRANCO, (W // 2, y), "centro", s)
            y += 18
        cores = [CIANO, AZUL_PUC_CLARO, VERDE, ROXO]
        for i, (ic, nome, sigla) in enumerate(SOBRE_AREAS):
            r = pygame.Rect(10 + i * 117, 126, 109, 60)
            ret_gradiente(s, r, GRAD_CIMA, GRAD_BAIXO, 10)
            ret_arredondado(s, BORDA, r, 10, 1)
            self.poe_icone(s, ic, r.centerx, r.y + 22, cores[i], 0.8)
            rot = nome + (" · " + sigla if sigla else "")
            self.escreve(rot, self.f_peq_n, BRANCO, (r.centerx, r.bottom - 18), "centro", s)
        y = 192
        for linha in SOBRE_CONTATO:
            self.escreve(linha, self.f_peq, CINZA, (W // 2, y), "centro", s)
            y += 15

    def desenha_info(self, s):
        agora = time.time()
        if agora - self.info_em > 1.5 or not self.info:
            amostra = cpu_amostra()
            if amostra and self.cpu_ant and amostra[0] > self.cpu_ant[0]:
                dt = amostra[0] - self.cpu_ant[0]
                self.cpu = 1 - (amostra[1] - self.cpu_ant[1]) / dt
            self.cpu_ant = amostra
            mem_txt, mem = memoria()
            dsk_txt, dsk = disco()
            self.info = {
                "linhas": [("Rede", self.ip or "sem rede"),
                           ("Ligada há", tempo_ligado()),
                           ("Sistema", "Debian 8 · Linux " + self.kernel)],
                "barras": [("CPU", "%d%%" % round(self.cpu * 100), self.cpu),
                           ("Memória", mem_txt, mem),
                           ("Cartão SD", dsk_txt, dsk)],
            }
            self.info_em = agora
        y = 84
        for rot, val in self.info["linhas"]:
            self.escreve(rot, self.f_txt, CINZA, (16, y), sup=s)
            self.escreve(val, self.f_txt, BRANCO, (120, y), sup=s)
            y += 20
        y += 4
        for rot, val, frac in self.info["barras"]:
            self.escreve(rot, self.f_txt, CINZA, (16, y), sup=s)
            barra = pygame.Rect(120, y + 4, 200, 10)
            ret_arredondado(s, BOTAO, barra, 5)
            cor = VERDE if frac < 0.7 else (LARANJA if frac < 0.9 else VERMELHO)
            larg = max(10, int(barra.w * min(1.0, frac)))
            ret_arredondado(s, cor, (barra.x, barra.y, larg, barra.h), 5)
            self.escreve(val, self.f_txt, BRANCO, (332, y), sup=s)
            y += 20

    # ---- quadro
    def checa_aviso(self):
        """Aviso novo gravado pelo aviso.py (gol, fim de jogo...)? Monta a faixa."""
        try:
            mt = os.path.getmtime(AVISO_ARQ)
        except OSError:
            return
        if mt == self.aviso_mt:
            return
        self.aviso_mt = mt
        d = self.le_json(AVISO_ARQ)
        if not d or time.time() - d.get("t", 0) > 15:
            return
        try:
            import aviso
            f = aviso.faixa(d.get("titulo", ""), d.get("texto", ""), tuple(d.get("cor") or CIANO), d.get("escudo"))
            self.aviso = (f.convert(), time.time())
        except Exception as e:
            print("aviso:", e, file=sys.stderr)

    def desenha_aviso(self, agora):
        """Faixa do aviso deslizando no topo, por cima de qualquer tela. Devolve True se desenhou."""
        faixa, t0 = self.aviso
        idade = agora - t0
        if idade > AVISO_SEG:
            self.aviso = None
            self.chave_base = None            # redesenha a tela por baixo, sem a faixa
            return False
        h = faixa.get_height()
        entra = min(1.0, idade / 0.3)
        sai = min(1.0, (AVISO_SEG - idade) / 0.3)
        y = -h + int(h * suave(min(entra, sai)))
        self.sup.blit(self.base, (0, 0))
        self.sup.blit(faixa, (0, y))
        pygame.display.flip()
        return True

    def desenha(self, forcar=False):
        agora = time.time()
        if self.modo == "wifi":
            self.wifi_atualiza(agora)
        if agora - self.ip_em > 10:
            self.ip = ip_atual()
            self.ip_em = agora
        chave = (self.modo, self.confirma, self.pagina, self.inicio_pag, self.foco, int(agora // 60), self.ip,
                 int(agora // 2) if self.modo == "sistema" else (int(agora) if self.modo == "relogio" else 0),
                 (self.morse_txt, self.morse_pos, self.morse_tocando, int(agora * 2))
                 if self.modo == "morse" else (int(agora // 30) if self.modo in ("futebol", "internet", "cotacao", "noticias",
                                                                    "noticia", "avioes", "onibus") else 0),
                 self.moeda_sel, self.not_sel, self.not_assunto, self.av_vista,
                 int(agora // 5) if self.modo == "avioes" and self.av_vista == "perto" else 0,
                 int(agora) if self.modo == "f1" and self.f1_contagem_segundos() else 0, self.f1_tab,
                 (self.wifi_ver, self.wifi_buscando, self.wifi_conectando, self.wifi_msg, self.wifi_aviso_senha,
                  len(self.wifi_senha), self.wifi_senha if self.wifi_mostra else "",
                  int(agora * 2) if self.modo == "wifisenha" else 0)
                 if self.modo in ("wifi", "wifisenha") else 0)
        if self.aviso:
            if forcar or chave != self.chave_base:
                self.compoe(self.base)
                self.chave_base = chave
            if self.desenha_aviso(agora):
                return
            forcar = True
        if forcar or chave != self.chave_base:
            self.compoe(self.base)
            self.chave_base = chave
            self.sup.blit(self.base, (0, 0))
            if self.modo not in TELA_CHEIA:
                self.linha_topo(self.sup, agora)
            pygame.display.flip()
        elif self.modo not in TELA_CHEIA:
            self.linha_topo(self.sup, agora)
            pygame.display.update(pygame.Rect(0, CAB_ALT, W, 2))

    def transicao(self, direcao, tela_cheia=False):
        """Desliza o corpo da tela (o topo fica parado, menos na galeria). direcao: 1 = entra pela direita."""
        antigo = self.sup.copy()
        self.compoe(self.base)
        self.chave_base = None
        topo = 0 if tela_cheia else CORPO_Y
        corpo = pygame.Rect(0, topo, W, H - topo)
        passos = 6
        relogio = pygame.time.Clock()
        for i in range(1, passos + 1):
            t = suave(i / passos)
            dx = int(W * t)
            if topo:
                self.sup.blit(self.base, (0, 0), pygame.Rect(0, 0, W, topo))
            if direcao > 0:
                self.sup.blit(antigo, (-dx, topo), corpo)
                self.sup.blit(self.base, (W - dx, topo), corpo)
            else:
                self.sup.blit(antigo, (dx, topo), corpo)
                self.sup.blit(self.base, (dx - W, topo), corpo)
            pygame.display.flip()
            relogio.tick(40)

    def aperta(self, chave):
        """Mostra o botao apertado na hora (so a area dele)."""
        for b in self.botoes():
            if b.chave == chave:
                self.desenha_botao(self.sup, b, True)
                pygame.display.update(b.ret.inflate(6, 6))
                return

    # ---- protecao de tela: vitrine com o C-2
    def carrega_mascote(self):
        if self.mascote is None:
            try:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import c2
                self.mascote = (c2, c2.Mascote())
            except Exception as ex:                  # sem C-2: usa a protecao simples
                print("vitrine sem C-2:", ex, file=sys.stderr)
                self.mascote = False
        return self.mascote

    def fundo_vitrine(self):
        f = pygame.Surface((W, H))
        for y in range(H):
            f.fill(mistura((30, 44, 76), (12, 18, 34), y / H), (0, y, W, 1))
        chao = 214
        for y in range(chao, H):
            f.fill(mistura((52, 62, 92), (26, 32, 50), (y - chao) / (H - chao)), (0, y, W, 1))
        pygame.draw.line(f, (84, 98, 132), (0, chao), (W, chao), 2)
        return f

    def cartaz_vitrine(self, agora):
        """Cartaz branco do topo: logo do LSA e relogio."""
        c = pygame.Surface((300, 66))
        c.fill((0, 0, 0))
        c.set_colorkey((0, 0, 0))
        ret_arredondado(c, CAB, (0, 0, 300, 66), 14)
        if self.logo:
            c.blit(self.logo, (16, 13))
        lt = time.localtime(agora)
        hora = time.strftime("%H:%M", lt) if agora > RELOGIO_OK else "--:--"
        self.escreve(hora, self.f_rel, CAB_TXT, (284, 6), "dir", c)
        if agora > RELOGIO_OK:
            data = "%s, %d %s" % (DIAS[lt.tm_wday], lt.tm_mday, MESES[lt.tm_mon - 1])
            self.escreve(data, self.f_peq, CAB_CINZA, (284, 42), "dir", c)
        return c

    def roda_descanso(self):
        m = self.carrega_mascote()
        if not m:
            return self.roda_descanso_simples()
        c2, robo = m
        fundo = self.fundo_vitrine()
        relogio = pygame.time.Clock()
        chao_y = 236
        x, alvo, para_ate = 240.0, 240.0, 0
        fala, fala_ate, prox_fala = "", 0, time.time() + 2
        minuto = -1
        sujo = []
        t0 = time.time()
        while True:
            agora = time.time()
            t = agora - t0
            if int(agora // 60) != minuto:          # cartaz com relogio: redesenha tudo
                minuto = int(agora // 60)
                fundo = self.fundo_vitrine()
                fundo.blit(self.cartaz_vitrine(agora), (90, 20))
                self.sup.blit(fundo, (0, 0))
                pygame.display.flip()
                sujo = []
            # anda, para, acena e fala
            dt = 1.0 / 8
            if agora > para_ate and abs(alvo - x) < 2:
                if random.random() < 0.5:
                    alvo = random.uniform(70, W - 70)
                else:
                    para_ate = agora + 3
                    robo.anim = ("feliz", agora + 2)
            x += max(-36 * dt, min(36 * dt, alvo - x))
            robo.rx, robo.alvo_x = x, alvo
            robo.olhar = [max(-1.0, min(1.0, (alvo - x) / 40.0)), 0.0]
            if agora > prox_fala:
                fala, fala_ate = random.choice(VITRINE_FRASES), agora + 4
                robo.fala_ate = agora + 1.6          # boca de LEDs "fala" junto
                prox_fala = agora + random.uniform(7, 12)
                robo.anim = ("feliz", agora + 1.5)
            # apaga o quadro anterior so onde precisa
            for r in sujo:
                self.sup.blit(fundo, r, r)
            novo = []
            cr = robo.desenha_robo(self.sup, x, chao_y, t)
            area_robo = pygame.Rect(int(x) - 70, cr.y - 30, 140, chao_y - cr.y + 40)
            novo.append(area_robo)
            if agora < fala_ate:
                linhas = c2.quebra(fala, self.f_peq_n, 150)[:2]
                larg = max(self.f_peq_n.size(l)[0] for l in linhas) + 18
                alt = 15 * len(linhas) + 12
                bx = cr.right + 8 if x < W / 2 else cr.x - larg - 8
                bx = max(4, min(W - larg - 4, bx))
                caixa = pygame.Rect(bx, max(92, cr.y - 6), larg, alt)
                ret_arredondado(self.sup, (6, 10, 20), caixa.move(0, 2), 10)
                ret_arredondado(self.sup, (255, 255, 255), caixa, 10)
                for i, l in enumerate(linhas):
                    self.escreve(l, self.f_peq_n, CAB_TXT, (caixa.centerx, caixa.y + 6 + i * 15), "centro")
                novo.append(caixa.inflate(4, 6))
            pygame.display.update(sujo + novo)
            sujo = novo
            for ev in pygame.event.get():
                if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                    return
                if ev.type == pygame.QUIT:
                    self.sai("nada")
            if self.placa.le():
                return
            relogio.tick(8)

    def roda_descanso_simples(self):
        """Tela escura com logos e relogio que mudam de lugar; qualquer toque/tecla acorda."""
        relogio = pygame.time.Clock()
        cartao = pygame.Surface((262, 112))
        pos_em = 0
        pos = (0, 0)
        while True:
            agora = time.time()
            if agora - pos_em > 12:
                pos_em = agora
                pos = (random.randint(8, W - 270), random.randint(8, H - 120))
                cartao.fill((4, 6, 12))
                ret_arredondado(cartao, CAB, (0, 0, 262, 112), 14)
                x = 16
                if self.logo:
                    cartao.blit(self.logo, (x, 12))
                    x += self.logo.get_width() + 10
                if self.pucrs:
                    cartao.blit(self.pucrs, (x, 22))
                lt = time.localtime(agora)
                hora = time.strftime("%H:%M", lt) if agora > RELOGIO_OK else "--:--"
                self.escreve(hora, self.f_lsa, CAB_TXT, (16, 56), sup=cartao)
                if agora > RELOGIO_OK:
                    data = "%s, %d %s" % (DIAS[lt.tm_wday], lt.tm_mday, MESES[lt.tm_mon - 1])
                    self.escreve(data, self.f_txt, CAB_CINZA, (246, 82), "dir", cartao)
                self.sup.fill((4, 6, 12))
                self.sup.blit(cartao, pos)
                pygame.display.flip()
            for ev in pygame.event.get():
                if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                    return
                if ev.type == pygame.QUIT:
                    self.sai("nada")
            if self.placa.le():
                return
            relogio.tick(5)

    # ---- acoes
    def aciona(self, chave):
        teclado = self.foco is not None
        antes = (self.modo, self.pagina)
        if self.confirma:
            if chave == "sim":
                self.sai(self.confirma[0])
            self.confirma = None
            self.foco = 0 if teclado else None
            return
        if chave.startswith("pagina:"):
            self.muda_pagina(int(chave[7:]), 0 if teclado else None)
            return
        if chave in ("doom", "c2", "terminal"):
            self.sai(chave)
        elif chave == "gb":
            self.roms_cache = self.lista_roms = roms()
            if len(self.lista_roms) == 1:
                self.sai("gb:" + self.lista_roms[0])
            self.modo, self.pagina = "roms", 0
        elif chave.startswith("rom:"):
            self.sai("gb:" + chave[4:])
        elif chave == "sistema":
            self.modo, self.info_em = "sistema", 0
        elif chave == "sobre":
            self.modo = "sobre"
        elif chave == "galeria":
            self.gal_volta = self.modo
            self.modo, self.pagina, self.gal_em = "galeria", 0, time.time()
        elif chave == "jogos":
            self.roms_cache = roms()
            self.modo = "jogos"
        elif chave == "relogio":
            self.modo = "relogio"
        elif chave == "morse":
            self.modo = "morse"
        elif chave == "futebol":
            self.modo = "futebol"
        elif chave == "internet":
            self.modo = "internet"
        elif chave == "wifi":
            self.modo, self.pagina = "wifi", 0
            self.wifi_msg = ""
            self.wifi_buscar()
        elif chave == "wbusca":
            self.wifi_msg = ""
            self.wifi_buscar()
        elif chave.startswith("wpag:"):
            n = max(1, (len(self.wifi_redes) + WIFI_POR_PAG - 1) // WIFI_POR_PAG)
            self.pagina = (self.pagina + int(chave[5:])) % n
        elif chave.startswith("rede:"):
            self.wifi_escolhe(self.pagina * WIFI_POR_PAG + int(chave[5:]))
        elif chave.startswith("wk:"):
            if len(self.wifi_senha) < 63:
                self.wifi_senha += chave[3:]
                self.wifi_aviso_senha = ""
        elif chave == "wapaga":
            self.wifi_senha = self.wifi_senha[:-1]
        elif chave == "wmaiusc":
            self.wifi_maiusc = not self.wifi_maiusc
        elif chave == "wsimb":
            self.wifi_simb = not self.wifi_simb
        elif chave == "wmostra":
            self.wifi_mostra = not self.wifi_mostra
        elif chave == "wconectar":
            alvo = self.wifi_alvo
            if alvo and alvo["tipo"] == "wpa" and not 8 <= len(self.wifi_senha) <= 63:
                self.wifi_aviso_senha = "A senha tem que ter de 8 a 63 caracteres"
            elif alvo and alvo["tipo"] == "wep" and len(self.wifi_senha) not in (5, 13):
                self.wifi_aviso_senha = "Senha WEP: 5 ou 13 caracteres"
            elif alvo:
                senha, self.wifi_senha = self.wifi_senha, ""
                self.wifi_falhou.discard(alvo["nome"])
                self.modo = "wifi"
                self.wifi_conectar(alvo, senha)
        elif chave == "cotacao":
            self.modo = "cotacao"
        elif chave == "noticias":
            self.modo, self.pagina = "noticias", 0
        elif chave.startswith("assunto:"):
            self.not_assunto, self.pagina = int(chave[8:]), 0
        elif chave.startswith("av:"):
            self.av_vista = chave[3:]
        elif chave == "f1":
            self.modo = "f1"
        elif chave == "onibus":
            self.modo = "onibus"
        elif chave == "f1tab":
            self.modo = "f1tab"
        elif chave.startswith("f1:"):
            self.f1_tab = chave[3:]
        elif chave.startswith("not:"):
            self.modo, self.not_sel = "noticia", int(chave[4:])
        elif chave in ("nant", "nprox"):
            n = len(self.lista_noticias())
            if n:
                self.not_sel = (self.not_sel + (1 if chave == "nprox" else -1)) % n
                self.pagina = self.not_sel // NOT_POR_PAG
        elif chave == "avioes":
            self.modo, self.av_vista = "avioes", "mundo"
        elif chave.startswith("moeda:"):
            self.moeda_sel = chave[6:]
        elif chave.startswith("tecla:"):
            if len(self.morse_txt) < 26 and not self.morse_tocando:
                self.morse_txt += chave[6:]
        elif chave == "espaco":
            if self.morse_txt and not self.morse_txt.endswith(" ") and len(self.morse_txt) < 26:
                self.morse_txt += " "
        elif chave == "apaga":
            self.morse_txt = self.morse_txt[:-1]
        elif chave == "limpa":
            self.morse_txt = ""
        elif chave.startswith("frase:"):
            if not self.morse_tocando:
                self.morse_txt = chave[6:]
                self.toca_morse()
        elif chave == "tocar":
            self.toca_morse()
        elif chave in ("desligar", "reiniciar"):
            self.confirma = {"desligar": ("desligar", "Desligar", "Desligar a placa agora?", "desligar"),
                             "reiniciar": ("reiniciar", "Reiniciar", "Reiniciar a placa agora?", "reiniciar")}[chave]
            self.foco = 0 if teclado else None
            return
        elif chave == "voltar":
            self.morse_parar = True
            if self.modo == "galeria":
                self.modo, self.pagina = getattr(self, "gal_volta", "inicio"), 0
            elif self.modo in ("roms", "morse"):
                self.modo, self.pagina = "inicio", 0         # jogos ficam na pagina 3 da tela inicial
            elif self.modo == "internet":
                self.modo = "sistema"
            elif self.modo == "wifi":
                self.modo, self.pagina = "internet", 0
            elif self.modo == "wifisenha":
                self.modo, self.wifi_senha = "wifi", ""
            elif self.modo == "noticia":
                self.modo = "noticias"
            elif self.modo == "f1tab":
                self.modo = "f1"
            else:
                self.modo = "inicio"
        elif chave in ("ant", "prox"):
            if self.modo == "noticias":
                n = max(1, (len(self.lista_noticias()) + NOT_POR_PAG - 1) // NOT_POR_PAG)
            else:
                n = len(GALERIA) if self.modo == "galeria" else (len(self.lista_roms) + 2) // 3
            self.pagina = (self.pagina + (1 if chave == "prox" else -1)) % n
            self.gal_em = time.time()
        if (self.modo, self.pagina) != antes:
            if not (chave in ("ant", "prox") and teclado):
                self.foco = 0 if teclado else None
            volta = self.modo == "inicio" or chave in ("ant", "voltar", "wconectar")
            self.transicao(-1 if volta else 1, antes[0] in TELA_CHEIA or self.modo in TELA_CHEIA)

    def volta(self):
        if self.confirma:
            return "nao"
        if self.modo == "inicio":
            return "pagina:0" if self.inicio_pag else None
        return "voltar"

    def move_foco(self, dx, dy):
        n = len(self.botoes())
        if not n:
            return
        if self.foco is None:
            self.foco = 0
            return
        if self.modo == "inicio" and not self.confirma and dx and not 0 <= self.foco + dx < n:
            nova = (self.inicio_pag + dx) % PAGINAS_INICIO
            atual, self.inicio_pag = self.inicio_pag, nova
            n_nova = len(self.botoes())                 # as paginas nao tem o mesmo numero de apps
            self.inicio_pag = atual
            self.muda_pagina(nova, 0 if dx > 0 else n_nova - 1)
            return
        colunas = {"inicio": n if n <= 4 else 3, "jogos": 3, "morse": 10, "wifisenha": 10}.get(self.modo, 1) if not self.confirma else 1
        passo = dx + dy * colunas
        self.foco = (self.foco + passo) % n

    def tecla_navegacao(self, t):
        """t: 'cima', 'baixo', 'esq', 'dir', 'ok', 'voltar', 'inicio'. Devolve a chave a acionar."""
        if self.modo == "relogio":
            return "voltar"
        if self.modo == "galeria" and not self.confirma and t in ("esq", "dir", "ok"):
            return "ant" if t == "esq" else "prox"
        if t in ("cima", "baixo", "esq", "dir"):
            dx, dy = {"cima": (0, -1), "baixo": (0, 1), "esq": (-1, 0), "dir": (1, 0)}[t]
            self.move_foco(dx, dy)
        elif t == "ok":
            bs = self.botoes()
            if self.foco is None:
                self.foco = 0
            elif self.foco < len(bs):
                return bs[self.foco].chave
        elif t == "voltar":
            return self.volta()
        elif t == "inicio":
            if self.confirma:
                return "nao"
            if self.modo != "inicio":
                return "voltar"
            if self.inicio_pag:
                return "pagina:0"
        return None

    def abertura(self):
        """Logo completo e barra de carregamento; toque ou tecla pula."""
        img = imagem(ABERTURA)
        if img is None:
            return
        relogio = pygame.time.Clock()
        if os.environ.get("LSA_ABERTURA_NO_FB") != "1":
            for i in range(1, 9):
                self.sup.fill((0, 0, 0))
                img.set_alpha(i * 32 - 1)
                self.sup.blit(img, (0, 0))
                pygame.display.flip()
                relogio.tick(20)
            img.set_alpha(None)
        self.sup.blit(img, (0, 0))
        pygame.display.flip()
        barra = pygame.Rect(140, 246, 200, 4)
        t0 = time.time()
        aquecido = False
        while True:
            for ev in pygame.event.get():
                if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                    return
            if self.placa.le():
                return
            if not aquecido:          # aproveita a abertura para montar a tela principal
                self.monta_tela()
                aquecido = True
                t0 = max(t0, time.time() - ABERTURA_SEG * 0.6)
            frac = (time.time() - t0) / ABERTURA_SEG
            if frac >= 1:
                return
            self.sup.fill((14, 40, 64), barra)
            self.sup.fill(CIANO, (barra.x, barra.y, int(barra.w * frac), barra.h))
            pygame.display.update(barra)
            relogio.tick(15)

    def roda(self):
        if os.environ.get("LSA_ABERTURA") == "1":
            self.abertura()
            pygame.event.clear()
        relogio = pygame.time.Clock()
        teclas_nav = {pygame.K_UP: "cima", pygame.K_DOWN: "baixo", pygame.K_LEFT: "esq",
                      pygame.K_RIGHT: "dir", pygame.K_RETURN: "ok", pygame.K_KP_ENTER: "ok",
                      pygame.K_SPACE: "ok", pygame.K_ESCAPE: "voltar", pygame.K_BACKSPACE: "voltar",
                      pygame.K_HOME: "inicio"}
        placa_nav = {K_UP: "cima", K_DOWN: "baixo", K_LEFT: "esq", K_RIGHT: "dir", K_MENU: "ok",
                     K_BACK: "voltar", K_K7: "inicio", K_HOME: "inicio"}
        # telas e botoes apertados montados aos poucos quando a placa esta parada
        aquecer = [("inicio", True, 0), ("inicio", False, 1), ("inicio", True, 1), ("sobre", False, 0),
                   ("sistema", False, 0), ("sobre", True, 0), ("sistema", True, 0)]
        while True:
            chave = None
            mexeu = False
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.sai("nada")
                if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.arrasto:
                    (x0, y0), self.arrasto = self.arrasto, None
                    dx, dy = ev.pos[0] - x0, ev.pos[1] - y0
                    if self.modo == "inicio" and not self.confirma:
                        if abs(dx) >= ARRASTO_MIN and abs(dx) > abs(dy):
                            alvo = self.inicio_pag + (1 if dx < 0 else -1)
                            if 0 <= alvo < PAGINAS_INICIO:
                                chave = "pagina:%d" % alvo
                        elif y0 > 226:            # toque nas bolinhas: outra pagina
                            chave = "pagina:%d" % (self.inicio_pag + 1)
                        else:
                            for b in self.botoes():
                                if b.ret.collidepoint((x0, y0)):
                                    chave = b.chave
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.modo == "inicio" \
                        and not self.confirma:
                    mexeu = True
                    self.bip()
                    self.foco = None
                    self.arrasto = ev.pos
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    mexeu = True
                    self.bip()
                    self.foco = None
                    for b in self.botoes():
                        if b.ret.collidepoint(ev.pos):
                            chave = b.chave
                    if self.modo == "relogio":
                        chave = "voltar"
                    if not chave and self.modo == "galeria" and ev.pos[1] > CORPO_Y:
                        chave = "ant" if ev.pos[0] < W // 3 else "prox"
                elif ev.type == pygame.KEYDOWN:
                    mexeu = True
                    self.bip()
                    if ev.key in teclas_nav:
                        chave = self.tecla_navegacao(teclas_nav[ev.key])
                    elif pygame.K_1 <= ev.key <= pygame.K_9:
                        bs = self.botoes()
                        i = ev.key - pygame.K_1
                        if i < len(bs):
                            chave = bs[i].chave
                if chave:
                    break
            if not chave:
                for cod in self.placa.le():
                    mexeu = True
                    self.bip()
                    if cod in placa_nav:
                        chave = self.tecla_navegacao(placa_nav[cod])
                        if chave:
                            break
            agora = time.time()
            if mexeu:
                self.ultimo_uso = agora
            if chave:
                self.aperta(chave)
                pygame.time.wait(70)
                self.aciona(chave)
                pygame.event.clear()
                self.placa.le()
                self.ultimo_uso = time.time()
            elif self.modo == "galeria" and agora - self.gal_em > GALERIA_SEG:
                self.aciona("prox")
            elif DESCANSO_SEG > 0 and agora - self.ultimo_uso > DESCANSO_SEG and not self.confirma \
                    and self.modo != "relogio":
                self.roda_descanso()
                pygame.event.clear()
                self.placa.le()
                self.modo, self.foco, self.ultimo_uso = "inicio", None, time.time()
                self.c2_txt = c2_resumo()
                self.chave_base = None
            elif agora - self.ultimo_uso > 8 and agora - self.avioes_visto > 30 and not self.confirma:
                self.avioes_visto = agora             # confere 1x a cada 30 s se chegou leitura nova
                if self.avioes_velho()[1]:
                    self.prepara_avioes()
            elif aquecer and agora - self.ultimo_uso > 1.5 and not self.confirma:
                # monta de antemao (um item por quadro) telas e botoes apertados
                item = aquecer.pop(0)
                modo, self.modo = self.modo, item[0]
                pag, self.inicio_pag = self.inicio_pag, item[2] if item[0] == "inicio" else self.inicio_pag
                rascunho = self.monta_tela().copy()
                if item[1]:
                    for b in self.botoes():
                        self.desenha_botao(rascunho, b, True)
                self.modo, self.inicio_pag = modo, pag
            self.checa_aviso()
            self.desenha()
            # parada ha mais de 20 s: anima mais devagar para poupar a CPU (menos com aviso na tela)
            relogio.tick(FPS if agora - self.ultimo_uso < 20 or self.aviso else 5)


def main():
    saida = sys.argv[1] if len(sys.argv) > 1 else "/tmp/lsa-acao"
    try:
        Tela(saida).roda()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()

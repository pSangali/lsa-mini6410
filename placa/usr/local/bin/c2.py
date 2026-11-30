# -*- coding: utf-8 -*-
"""C-2: robozinho virtual (estilo Tamagotchi) para a tela 480x272 da Mini6410.

Versao 2: visual da tela do LSA, robo mais expressivo que anda pelo laboratorio,
minijogos (Adivinha, Memoria de luzes, Pega-pecas), pecas como moeda, oficina
com acessorios/pinturas e conquistas.

Roda em Python 2.7 + pygame 1.9.1 (placa) e Python 3 + pygame 2 (PC, testes).
Usa o lsa.py (mesma pasta) para desenhos, fontes e botoes da placa.
Controles: toque; teclado (setas, Enter, Esc, 1-6); botoes da placa:
K1-K4 setas, K5 ok, K6 voltar, K7/K8 salvar e voltar para o menu do LSA.
O estado fica em ~/.c2/estado.json (compativel com a versao 1).
"""
from __future__ import division, print_function, unicode_literals

import json
import math
import os
import random
import struct
import sys
import time
import wave

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lsa as ui                                     # noqa: E402  (desenho/fontes/botoes da tela do LSA)
from lsa import (ret_arredondado, ret_gradiente, mistura, Pincel, fonte, imagem,  # noqa: E402
                 BotoesPlaca, BRANCO, CINZA, CIANO, LARANJA, VERDE, VERMELHO, AMARELO, ROXO,
                 CAB, CAB_TXT, CAB_CINZA, AZUL_PUC, AZUL_PUC_CLARO, GRAD_CIMA, GRAD_BAIXO,
                 GRAD_CIMA_ON, GRAD_BAIXO_ON, BORDA)

W, H = 480, 272
FPS = 12
PASTA = os.path.expanduser(os.environ.get("C2_PASTA", "~/.c2"))
ARQ = os.path.join(PASTA, "estado.json")
RELOGIO_OK = 1500000000      # antes disso o relogio da placa ainda nao foi acertado (liga em 2001)
MAX_OFFLINE_H = 72           # simula no maximo 3 dias fora

TOPO = 36                    # faixa branca
CENA = pygame.Rect(0, TOPO + 2, 300, 174)
PAINEL = pygame.Rect(300, TOPO + 2, 180, 174)
BARRA = pygame.Rect(0, 214, W, 58)
CHAO_Y = 200                 # onde as esteiras encostam

ROSA = (255, 120, 170)
FURO = (0, 0, 0, 0)          # desenhado numa superficie com alfa vira transparente
OURO = (240, 190, 60)
TELA_VISOR = (12, 22, 42)

STATS = [("bateria", "Bateria", "raio", AMARELO), ("alegria", "Alegria", "coracao", ROSA),
         ("oleo", "Óleo", "gota", OURO), ("saude", "Saúde", "cruz", VERDE)]

# variacao por hora (acordado, dormindo)
TAXAS = {
    "bateria": (-5.0, -1.0),
    "alegria": (-4.0, -0.5),
    "oleo": (-3.5, -1.0),
}

PINTURAS = {
    "prata": ((190, 206, 222), (128, 146, 170)),
    "laranja": ((255, 170, 90), (206, 110, 40)),
    "azul": ((90, 170, 230), (0, 82, 140)),
    "verde": ((140, 220, 150), (60, 150, 90)),
}

# (chave, nome, preco, lugar)
LOJA = [("bone", "Boné LSA", 30, "cabeca"), ("oculos", "Óculos escuros", 40, "rosto"),
        ("gravata", "Gravatinha", 25, "pescoco"), ("cachecol", "Cachecol", 35, "pescoco"),
        ("cartola", "Cartola", 60, "cabeca"), ("coroa", "Coroa", 120, "cabeca"),
        ("p_laranja", "Pintura laranja", 50, "pintura"), ("p_azul", "Pintura azul", 50, "pintura"),
        ("p_verde", "Pintura verde", 50, "pintura")]

# (chave, nome, descricao)
CONQUISTAS = [("carga", "Primeira carga", "Carregar o C-2"),
              ("mecanico", "Mecânico", "Consertar 5 bugs"),
              ("oleo10", "Bem lubrificado", "Dar óleo 10 vezes"),
              ("jogador", "Jogador", "Jogar 10 partidas"),
              ("memoria", "Memória de robô", "Chegar ao nível 8 na Memória"),
              ("pegador", "Pegador", "Pegar 25 peças numa rodada"),
              ("estilo", "Cheio de estilo", "Ter 3 acessórios"),
              ("veterano", "Veterano", "Chegar à versão 2.0 Turbo"),
              ("rico", "Economista", "Juntar 200 peças")]


# ---------------------------------------------------------------- estado ----
def estado_novo(agora):
    return {"nasceu": agora, "ultimo": agora, "bateria": 80.0, "alegria": 80.0,
            "oleo": 90.0, "saude": 100.0, "dormindo": False, "dormiu_em": 0,
            "desligado": False, "bug": False}


def completa(e):
    """Campos da versao 2 (o save da versao 1 continua valendo)."""
    e.setdefault("pecas", 20)
    e.setdefault("itens", [])
    e.setdefault("usando", {})
    e.setdefault("conquistas", [])
    e.setdefault("cont", {})
    e.setdefault("recordes", {})
    return e


def carregar():
    try:
        with open(ARQ) as f:
            e = json.load(f)
        base = estado_novo(time.time())
        base.update(e)
        return completa(base)
    except (IOError, OSError, ValueError):
        return None


def salvar(e):
    try:
        if not os.path.isdir(PASTA):
            os.makedirs(PASTA)
        tmp = ARQ + ".tmp"
        with open(tmp, "w") as f:
            json.dump(e, f)
        os.rename(tmp, ARQ)
    except (IOError, OSError):
        pass


def limita(v):
    return max(0.0, min(100.0, v))


def simula(e, horas):
    """Avanca o tempo do C-2 em 'horas' (pode ser fracao)."""
    passo = 1 / 60.0
    while horas > 1e-9:
        h = min(passo, horas)
        horas -= h
        if e["desligado"]:
            e["alegria"] = limita(e["alegria"] - 0.5 * h)
            continue
        d = 1 if e["dormindo"] else 0
        for k, taxa in TAXAS.items():
            e[k] = limita(e[k] + taxa[d] * h)
        baixos = sum(1 for k in ("bateria", "alegria", "oleo") if e[k] < 20)
        if baixos:
            e["saude"] = limita(e["saude"] - 4.0 * baixos * h)
        elif not e["bug"]:
            e["saude"] = limita(e["saude"] + 1.5 * h)
        if e["bug"]:
            e["saude"] = limita(e["saude"] - 2.0 * h)
        chance = 0.04 + (0.25 if e["saude"] < 50 else 0) + (0.2 if e["oleo"] < 25 else 0)
        if not e["bug"] and random.random() < chance * h:
            e["bug"] = True
        if e["bateria"] <= 0:
            e["desligado"] = True
            e["dormindo"] = False
        if e["dormindo"] and e.get("dormiu_em") and e["ultimo"] - e["dormiu_em"] > 8 * 3600:
            e["dormindo"] = False


def idade_txt(e, agora):
    s = max(0, agora - e["nasceu"])
    d, h = int(s // 86400), int(s % 86400 // 3600)
    return "%dd %dh" % (d, h) if d else "%dh %dmin" % (h, int(s % 3600 // 60))


def versao(e, agora):
    dias = (agora - e["nasceu"]) / 86400.0 if e["nasceu"] else 0
    if dias < 1:
        return 0, "Protótipo"
    if dias < 4:
        return 1, "v1.0"
    return 2, "v2.0 Turbo"


def humor(e):
    """Emocao base a partir do estado."""
    if e["desligado"]:
        return "desligado"
    if e["dormindo"]:
        return "sono"
    if e["bug"]:
        return "bug"
    if e["bateria"] < 20 or e["saude"] < 40 or e["alegria"] < 30 or e["oleo"] < 20:
        return "triste"
    if e["alegria"] > 60 and e["bateria"] > 30:
        return "feliz"
    return "normal"


def humor_txt(e):
    return {"desligado": "Desligado", "sono": "Dormindo", "bug": "Com bug!", "triste": "Precisa de você",
            "feliz": "Feliz", "normal": "Tranquilo"}[humor(e)]


# ----------------------------------------------------------------- sons -----
def gera_sons():
    pasta = os.path.join(PASTA, "sons2")
    if not os.path.isdir(pasta):
        os.makedirs(pasta)
    taxa = 22050

    def onda(notas, nome, vol=0.3, forma="quadrada"):
        caminho = os.path.join(pasta, nome + ".wav")
        if os.path.exists(caminho):
            return caminho
        amostras = []
        for freq, dur in notas:
            n = int(taxa * dur)
            for i in range(n):
                if freq <= 0:
                    v = 0
                elif forma == "quadrada":
                    v = 1 if (i * freq * 2 // taxa) % 2 == 0 else -1
                else:
                    v = math.sin(2 * math.pi * freq * i / taxa)
                env = min(1.0, (n - i) / (taxa * 0.02), i / (taxa * 0.004) + 0.01)
                amostras.append(int(v * vol * env * 32767))
        w = wave.open(caminho, "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes(b"".join(struct.pack(str("<h"), a) for a in amostras))
        w.close()
        return caminho

    sons = {
        "bip": onda([(1200, 0.05), (0, 0.03), (1600, 0.06)], "bip"),
        "feliz": onda([(880, 0.07), (1100, 0.07), (1320, 0.07), (1760, 0.12)], "feliz"),
        "triste": onda([(700, 0.12), (520, 0.12), (390, 0.22)], "triste"),
        "carga": onda([(400 + 60 * i, 0.03) for i in range(16)], "carga"),
        "erro": onda([(200, 0.1), (0, 0.05), (200, 0.1)], "erro"),
        "toque": onda([(1500, 0.025)], "toque", 0.2),
        "moeda": onda([(1320, 0.05), (1980, 0.09)], "moeda", 0.25),
        "conquista": onda([(784, 0.08), (988, 0.08), (1175, 0.08), (1568, 0.2)], "conquista", 0.3, "seno"),
        "compra": onda([(660, 0.06), (990, 0.06), (1320, 0.1)], "compra", 0.25),
        "dano": onda([(300, 0.06), (180, 0.12)], "dano"),
    }
    for i, f in enumerate((392, 523, 659, 784)):
        sons["pad%d" % i] = onda([(f, 0.28)], "pad%d" % i, 0.3, "seno")
    return sons


class Som(object):
    def __init__(self):
        self.ok = False
        self.s = {}
        try:
            pygame.mixer.init(22050, -16, 1, 1024)
            for k, c in gera_sons().items():
                self.s[k] = pygame.mixer.Sound(str(c))
            self.ok = True
        except Exception as ex:          # sem som, o jogo continua
            print("sem som:", ex)

    def toca(self, nome):
        if self.ok and nome in self.s:
            self.s[nome].play()


# --------------------------------------------------------------- icones -----
def icone_c2(sup, tipo, cx, cy, cor, e=1.0):
    """Icones extras do C-2 (os outros vem do lsa.desenha_icone)."""
    p = Pincel(sup, cx, cy, e, cor)
    if tipo == "raio":
        p.poli([(3, -18), (-10, 3), (-1, 3), (-4, 18), (10, -4), (1, -4)])
    elif tipo == "gota":
        p.poli([(0, -17), (-10, 2), (10, 2)])
        p.circ(0, 5, 10.5)
        p.circ(-4, 5, 3, cor=(255, 255, 255))
    elif tipo == "chave":
        p.linha(-12, 12, 6, -6, 5)
        p.circ(9, -9, 8)
        p.circ(12, -12, 4, cor=FURO)
        p.ret(11, -16, 6, 5, cor=FURO)
    elif tipo == "lua":
        p.circ(0, 0, 15)
        p.circ(7, -5, 13, cor=FURO)
    elif tipo == "sol":
        p.circ(0, 0, 8)
        for i in range(8):
            a = i * math.pi / 4
            p.linha(math.cos(a) * 12, math.sin(a) * 12, math.cos(a) * 18, math.sin(a) * 18, 2.5)
    elif tipo == "controle":
        p.ret(-20, -10, 40, 22, 9)
        p.linha(-12, 1, -4, 1, 3, cor=FURO)
        p.linha(-8, -3, -8, 5, 3, cor=FURO)
        p.circ(7, -1, 3, cor=FURO)
        p.circ(13, 4, 3, cor=FURO)
    elif tipo == "engrenagem":
        for i in range(8):
            a = i * math.pi / 4
            p.linha(math.cos(a) * 10, math.sin(a) * 10, math.cos(a) * 17, math.sin(a) * 17, 6)
        p.circ(0, 0, 12)
        p.circ(0, 0, 5, cor=FURO)
    elif tipo == "estrela":
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = 17 if i % 2 == 0 else 7
            pts.append((math.cos(a) * r, math.sin(a) * r))
        p.poli(pts)
    elif tipo == "coracao":
        p.circ(-6, -4, 7.5)
        p.circ(6, -4, 7.5)
        p.poli([(-13, -1), (13, -1), (0, 14)])
    elif tipo == "cruz":
        p.ret(-5, -15, 10, 30, 2)
        p.ret(-15, -5, 30, 10, 2)
    elif tipo == "cadeado":
        p.arco(0, -6, 9, 10, 0, math.pi, 3)
        p.ret(-12, -4, 24, 20, 3)
        p.circ(0, 5, 3, cor=FURO)
    elif tipo == "peca":
        for i in range(6):
            a = i * math.pi / 3
            p.linha(0, 0, math.cos(a) * 15, math.sin(a) * 15, 8)
        p.circ(0, 0, 11)
        p.circ(0, 0, 5, cor=FURO)
    elif tipo == "bug":
        p.elipse(0, 3, 9, 12)
        p.circ(0, -10, 6)
        for dy in (-2, 4, 10):
            p.linha(-8, dy, -16, dy - 4, 2)
            p.linha(8, dy, 16, dy - 4, 2)
        p.linha(-3, -15, -7, -20, 2)
        p.linha(3, -15, 7, -20, 2)
    elif tipo == "olho":
        p.elipse(0, 0, 17, 10, 2.5)
        p.circ(0, 0, 5)
    elif tipo == "seta_e":
        p.poli([(-16, 0), (2, -14), (2, 14)])
        p.ret(0, -6, 16, 12, 2)
    elif tipo == "seta_d":
        p.poli([(16, 0), (-2, -14), (-2, 14)])
        p.ret(-16, -6, 16, 12, 2)
    else:
        ui.desenha_icone(sup, tipo, cx, cy, cor, e)


def icone_suave(tipo, cor, e=1.0):
    """Desenha em 2x e reduz (antialias barato); FURO vira transparente."""
    lado = int(44 * e) + 2
    tela = pygame.Surface((lado * 2, lado * 2), pygame.SRCALPHA, 32)
    tela.fill((0, 0, 0, 0))
    icone_c2(tela, tipo, lado, lado, cor, e * 2)
    try:
        return pygame.transform.smoothscale(tela, (lado, lado))
    except (pygame.error, ValueError):
        return pygame.transform.scale(tela, (lado, lado))


def quebra(texto, f, larg):
    linhas, atual = [], ""
    for p in texto.split(" "):
        t = (atual + " " + p).strip()
        if f.size(t)[0] <= larg or not atual:
            atual = t
        else:
            linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


class Botao(object):
    def __init__(self, ret, chave, rotulo, icone=None, cor=CIANO, ativo=True, sub=""):
        self.ret = pygame.Rect(ret)
        self.chave, self.rotulo, self.icone, self.cor, self.ativo, self.sub = chave, rotulo, icone, cor, ativo, sub


class Particula(object):
    def __init__(self, x, y, vx, vy, vida, tipo, cor):
        self.x, self.y, self.vx, self.vy, self.vida, self.tipo, self.cor = x, y, vx, vy, vida, tipo, cor


# --------------------------------------------------------------- jogo -------
class Jogo(object):
    def __init__(self):
        pygame.init()
        fbcon = os.environ.get("SDL_VIDEODRIVER") == "fbcon"
        self.tela = pygame.display.set_mode((W, H), pygame.FULLSCREEN if fbcon else 0, 16)
        pygame.display.set_caption("C-2")
        try:
            pygame.mouse.set_visible(False)
        except pygame.error:
            pass
        self.f_peq = fonte(12)
        self.f_peq_n = fonte(12, True)
        self.f_txt = fonte(14)
        self.f_med = fonte(16, True)
        self.f_gra = fonte(22, True)
        self.f_enorme = fonte(34, True)
        self.cache = {}
        self.icones = {}
        self.blocos = {}
        self.som = Som()
        self.placa = BotoesPlaca(ui.BOTOES_DEV)
        logo = imagem(ui.LOGO, True)
        self.logo = self.logo_cartaz = None
        if logo:
            lw, lh = logo.get_size()
            self.logo = pygame.transform.smoothscale(logo, (lw * 18 // lh, 18))
            self.logo_cartaz = pygame.transform.smoothscale(logo, (72, lh * 72 // lw))
        self.pucrs = imagem(ui.PUCRS_PEQ)
        agora = time.time()
        self.e = carregar()
        novo = self.e is None
        if novo:
            self.e = completa(estado_novo(agora if agora > RELOGIO_OK else 0))
        self.atualiza_tempo(primeira=True)
        self.t0 = time.time()
        self.fala = ""
        self.fala_ate = 0
        self.anim = None          # (tipo, fim)
        self.modo = "principal"   # principal, jogos, loja, conquistas, adivinha, memoria, pega
        self.mj = None            # estado do minijogo
        self.foco = None
        self.toast = None         # (texto, icone, fim)
        self.particulas = []
        self.salvo_em = 0
        self.rx = 150.0           # posicao do robo na cena
        self.alvo_x = 150.0
        self.prox_passeio = time.time() + 6
        self.olhar = [0.0, 0.0]
        self.olhar_alvo = [0.0, 0.0]
        self.prox_olhar = time.time() + 2
        self.carinho_em = 0
        self.fundo_cena = None
        self.fundo_chave = None
        self.chave_ui = None
        self.diz("Bip-bup! Olá! Eu sou o C-2!" if novo else self.frase_humor(), 4)
        self.som.toca("feliz" if novo else "bip")
        self.confere_conquistas(silencio=True)

    # ---- tempo
    def atualiza_tempo(self, primeira=False):
        agora = time.time()
        if agora < RELOGIO_OK:
            return
        if not self.e["nasceu"]:
            self.e["nasceu"] = self.e["ultimo"] = agora
        dt = agora - self.e["ultimo"]
        if dt < 0:
            self.e["ultimo"] = agora
            return
        if primeira:
            dt = min(dt, MAX_OFFLINE_H * 3600)
        simula(self.e, dt / 3600.0)
        self.e["ultimo"] = agora

    # ---- util
    def texto(self, txt, f, cor):
        k = (txt, id(f), cor)
        s = self.cache.get(k)
        if s is None:
            if len(self.cache) > 400:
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
        (sup or self.tela).blit(s, (x, y))
        return s.get_width()

    def icone(self, tipo, cor, e=1.0):
        k = (tipo, cor, e)
        if k not in self.icones:
            self.icones[k] = icone_suave(tipo, cor, e)
        return self.icones[k]

    def poe_icone(self, tipo, cx, cy, cor, e=1.0, sup=None):
        s = self.icone(tipo, cor, e)
        (sup or self.tela).blit(s, (int(cx) - s.get_width() // 2, int(cy) - s.get_height() // 2))

    def diz(self, txt, seg=3):
        self.fala = txt
        self.fala_ate = time.time() + seg

    def conta(self, k, n=1):
        c = self.e["cont"]
        c[k] = c.get(k, 0) + n

    def ganha(self, n, x=None, y=None):
        if n <= 0:
            return
        self.e["pecas"] = self.e.get("pecas", 0) + n
        self.conta("pecas_total", n)
        self.som.toca("moeda")
        if x is not None:
            for i in range(min(8, n)):
                self.particulas.append(Particula(x, y, random.uniform(-40, 40), random.uniform(-90, -40),
                                                 1.0, "peca", OURO))
        self.confere_conquistas()

    def frase_humor(self):
        e = self.e
        if e["desligado"]:
            return "... (desligado: precisa carregar)"
        if e["dormindo"]:
            return "Zzz... modo descanso..."
        if e["bug"]:
            return "Erro 0xC2! Tem um bug em mim!"
        if e["bateria"] < 25:
            return "Bateria fraca... me carrega?"
        if e["oleo"] < 25:
            return "Tô rangendo... preciso de óleo!"
        if e["alegria"] < 25:
            return "Tô entediado... vamos jogar?"
        if e["saude"] < 40:
            return "Não tô me sentindo bem..."
        hora = time.localtime().tm_hour if time.time() > RELOGIO_OK else 12
        extra = ["Bom dia, humano!"] if 6 <= hora < 12 else (["Boa noite!"] if hora >= 19 else [])
        return random.choice(["Bip-bup!", "Tudo funcionando 100%!", "Beep boop :)",
                              "Sistemas OK!", "Oi, humano!", "Adoro o LSA!",
                              "Quer jogar comigo?", "Calculando... 42!"] + extra)

    # ---- conquistas
    def confere_conquistas(self, silencio=False):
        e = self.e
        c = e["cont"]
        r = e["recordes"]
        feito = {
            "carga": c.get("carregar", 0) >= 1,
            "mecanico": c.get("consertos", 0) >= 5,
            "oleo10": c.get("oleo", 0) >= 10,
            "jogador": c.get("partidas", 0) >= 10,
            "memoria": r.get("memoria", 0) >= 8,
            "pegador": r.get("pega", 0) >= 25,
            "estilo": len(e["itens"]) >= 3,
            "veterano": versao(e, time.time())[0] >= 2,
            "rico": c.get("pecas_total", 0) >= 200,
        }
        for k, nome, _ in CONQUISTAS:
            if feito.get(k) and k not in e["conquistas"]:
                e["conquistas"].append(k)
                if not silencio:
                    e["pecas"] += 20
                    self.toast = ("Conquista: " + nome + "  +20", "estrela", time.time() + 3.5)
                    self.som.toca("conquista")
                    self.confete()

    def confete(self):
        for i in range(24):
            self.particulas.append(Particula(random.uniform(20, 280), CENA.y + 4, random.uniform(-30, 30),
                                             random.uniform(10, 60), 1.8, "confete",
                                             random.choice((CIANO, LARANJA, ROSA, AMARELO, VERDE, ROXO))))

    # ---- cena (fundo pronto, refeito so quando muda dia/noite)
    def noite(self):
        e = self.e
        hora = time.localtime().tm_hour if time.time() > RELOGIO_OK else 12
        return e["dormindo"] or e["desligado"] or hora < 6 or hora >= 19, hora

    def monta_fundo_cena(self):
        noite, hora = self.noite()
        k = (noite, hora)
        if k == self.fundo_chave:
            return self.fundo_cena
        s = pygame.Surface(CENA.size)
        escuro = 0.45 if noite else 0.0
        for y in range(CENA.h):
            s.fill(mistura(mistura((40, 56, 92), (22, 32, 56), y / CENA.h), (0, 0, 0), escuro), (0, y, CENA.w, 1))
        # azulejos da parede
        for x in range(0, CENA.w, 30):
            pygame.draw.line(s, mistura((46, 64, 102), (0, 0, 0), escuro), (x, 0), (x, CHAO_Y - CENA.y - 18))
        # janela com o ceu conforme a hora
        jan = pygame.Rect(206, 14, 78, 60)
        if noite:
            ceu = ((10, 14, 40), (30, 30, 70))
        elif hora < 8 or hora >= 17:
            ceu = ((250, 160, 90), (120, 120, 190))
        else:
            ceu = ((120, 190, 250), (200, 230, 255))
        ret_arredondado(s, (70, 84, 110), jan.inflate(8, 8), 5)
        ret_gradiente(s, jan, ceu[0], ceu[1], 3)
        if noite:
            random.seed(7)
            for i in range(10):
                s.set_at((jan.x + random.randint(4, jan.w - 4), jan.y + random.randint(3, jan.h - 4)), (230, 230, 255))
            random.seed()
            pygame.draw.circle(s, (240, 240, 210), (jan.right - 16, jan.y + 14), 7)
            pygame.draw.circle(s, ceu[0], (jan.right - 13, jan.y + 12), 6)
        else:
            pygame.draw.circle(s, (255, 240, 160), (jan.right - 16, jan.y + 14), 7)
            for cx in (jan.x + 18, jan.x + 30):
                pygame.draw.circle(s, (255, 255, 255), (cx, jan.y + 40), 7)
        pygame.draw.line(s, (70, 84, 110), (jan.centerx, jan.y), (jan.centerx, jan.bottom), 3)
        pygame.draw.line(s, (70, 84, 110), (jan.x, jan.centery), (jan.right, jan.centery), 3)
        # cartaz do LSA (so o logo do laboratorio)
        cart = pygame.Rect(14, 14, 92, 50)
        ret_arredondado(s, (10, 14, 26), cart.move(2, 3), 5)
        ret_arredondado(s, mistura((255, 255, 255), (0, 0, 0), escuro * 0.8), cart, 5)
        if self.logo_cartaz:
            lg = self.logo_cartaz
            s.blit(lg, (cart.centerx - lg.get_width() // 2, cart.y + 9))
        faixa = pygame.Rect(cart.x + 6, cart.bottom - 10, cart.w - 12, 3)
        s.fill(mistura(AZUL_PUC_CLARO, (0, 0, 0), escuro), faixa)
        pygame.draw.circle(s, (200, 60, 60), (cart.centerx, cart.y + 3), 3)
        # prateleira com coisinhas
        pr = pygame.Rect(118, 58, 78, 5)
        pygame.draw.rect(s, (96, 70, 50), pr)
        pygame.draw.rect(s, (200, 80, 60), (pr.x + 6, pr.y - 16, 14, 16))
        pygame.draw.rect(s, (80, 160, 220), (pr.x + 24, pr.y - 22, 10, 22))
        pygame.draw.circle(s, (180, 180, 190), (pr.x + 52, pr.y - 9), 9, 3)
        pygame.draw.rect(s, (240, 200, 80), (pr.x + 64, pr.y - 12, 12, 12))
        # chao
        chao = CHAO_Y - CENA.y - 18
        for y in range(chao, CENA.h):
            s.fill(mistura(mistura((58, 66, 92), (34, 40, 60), (y - chao) / (CENA.h - chao)), (0, 0, 0), escuro),
                   (0, y, CENA.w, 1))
        pygame.draw.line(s, mistura((90, 100, 130), (0, 0, 0), escuro), (0, chao), (CENA.w, chao), 2)
        for i in range(-6, 12):
            x0 = CENA.w // 2 + i * 34
            pygame.draw.line(s, mistura((50, 58, 82), (0, 0, 0), escuro), (CENA.w // 2 + i * 18, chao),
                             (x0 + (x0 - CENA.w // 2) // 2, CENA.h))
        # base de carga
        base = pygame.Rect(6, chao - 30, 26, 34)
        ret_gradiente(s, base, (90, 100, 120), (50, 56, 70), 5)
        icone_c2(s, "raio", base.centerx, base.y + 12, AMARELO, 0.45)
        pygame.draw.rect(s, (30, 200, 90) if not noite else (20, 100, 50), (base.x + 6, base.bottom - 8, 14, 3))
        self.fundo_cena, self.fundo_chave = s, k
        return s

    # ---- robo
    def corpo_pronto(self, pintura, esc, desligado):
        """Tronco e cabeca (chapas, parafusos, visor) montados uma vez: gradiente e caro na placa."""
        k = ("corpo2", pintura, esc, desligado)
        if k in self.blocos:
            return self.blocos[k]
        claro, escuro = PINTURAS.get(pintura, PINTURAS["prata"])
        if desligado:
            claro, escuro = mistura(claro, (60, 60, 70), 0.6), mistura(escuro, (40, 40, 50), 0.6)
        sombra = mistura(escuro, (0, 0, 0), 0.35)
        luz = mistura(claro, (255, 255, 255), 0.35)

        def parafuso(sup, x, y):
            pygame.draw.circle(sup, sombra, (x, y), max(2, int(2.6 * esc)))
            pygame.draw.circle(sup, luz, (x - 1, y - 1), 1)

        # tronco: caixa de chapa com painel de status e grade de ventilacao
        tw, th = int(78 * esc), int(58 * esc)
        tronco = pygame.Surface((tw, th), pygame.SRCALPHA, 32)
        tronco.fill((0, 0, 0, 0))
        ret_gradiente(tronco, (0, 0, tw, th), claro, escuro, int(6 * esc))
        tronco.fill(luz, (int(5 * esc), 2, tw - int(10 * esc), 1))
        ret_arredondado(tronco, sombra, (0, 0, tw, th), int(6 * esc), 1)
        pygame.draw.line(tronco, sombra, (int(4 * esc), int(19 * esc)), (tw - int(5 * esc), int(19 * esc)))
        placa = pygame.Rect(int(6 * esc), int(4 * esc), int(40 * esc), int(13 * esc))
        ret_arredondado(tronco, (90, 70, 50) if desligado else LARANJA, placa, 2)
        txt = self.f_peq_n.render("C-2", True, (40, 24, 10))
        tronco.blit(txt, txt.get_rect(center=placa.center))
        painel = pygame.Rect(int(8 * esc), int(24 * esc), int(36 * esc), int(24 * esc))
        ret_arredondado(tronco, (8, 12, 20), painel.inflate(2, 2), 3)
        ret_arredondado(tronco, (14, 20, 32), painel, 3)
        for i in range(5):                       # grade de ventilacao
            x = tw - int((30 - i * 5) * esc)
            pygame.draw.line(tronco, sombra, (x, int(25 * esc)), (x + int(3 * esc), int(46 * esc)), 2)
        for x in (int(5 * esc), tw - int(6 * esc)):
            for y in (int(5 * esc), th - int(6 * esc)):
                parafuso(tronco, x, y)
        # cabeca: caixa com visor de vidro, testa e queixo com frestas
        hw, hh = int(92 * esc), int(60 * esc)
        cab = pygame.Surface((hw, hh), pygame.SRCALPHA, 32)
        cab.fill((0, 0, 0, 0))
        ret_gradiente(cab, (0, 0, hw, hh), claro, escuro, int(8 * esc))
        cab.fill(luz, (int(7 * esc), 2, hw - int(14 * esc), 1))
        ret_arredondado(cab, sombra, (0, 0, hw, hh), int(8 * esc), 1)
        visor = pygame.Rect(int(8 * esc), int(10 * esc), hw - int(16 * esc), int(36 * esc))
        ret_arredondado(cab, (4, 6, 12), visor.inflate(4, 4), int(5 * esc))
        ret_arredondado(cab, (18, 18, 22) if desligado else (6, 14, 26), visor, int(4 * esc))
        if not desligado:
            pygame.draw.line(cab, (34, 52, 76), (visor.x + 4, visor.y + 3), (visor.x + int(18 * esc), visor.y + 3), 2)
        for i in range(4):                       # frestas do queixo
            x = hw // 2 - int(15 * esc) + i * int(10 * esc)
            pygame.draw.line(cab, sombra, (x, hh - int(8 * esc)), (x + int(6 * esc), hh - int(8 * esc)), 2)
        for x in (int(4 * esc), hw - int(5 * esc)):
            parafuso(cab, x, int(5 * esc))
            parafuso(cab, x, hh - int(5 * esc))
        self.blocos[k] = (tronco, cab, visor)
        return self.blocos[k]

    def esteira_pronta(self, esc, escuro, fase):
        k = ("esteira", esc, escuro, fase)
        img = self.blocos.get(k)
        if img is not None:
            return img
        metal, metal_esc = (64, 70, 84), (36, 40, 50)
        w, h = int(42 * esc) + 2, int(24 * esc) + int(4 * esc)
        img = pygame.Surface((w, h), pygame.SRCALPHA, 32)
        img.fill((0, 0, 0, 0))
        er = pygame.Rect(1, h - int(24 * esc), int(42 * esc), int(24 * esc))
        ret_arredondado(img, (30, 32, 40), er, int(11 * esc))
        desl = fase * (er.w / 7.0) / 6.0
        for i in range(7):
            px = er.x + 3 + int((i * er.w / 7.0 + desl) % (er.w - 6))
            pygame.draw.line(img, (70, 74, 88), (px, er.y + 1), (px, er.y + 3))
            pygame.draw.line(img, (70, 74, 88), (px, er.bottom - 3), (px, er.bottom - 1))
        for i in range(3):
            rx = er.x + int((9 + i * 12) * esc)
            pygame.draw.circle(img, metal, (rx, er.centery + 1), max(3, int(6 * esc)))
            pygame.draw.circle(img, metal_esc, (rx, er.centery + 1), max(1, int(2.5 * esc)))
        ret_arredondado(img, escuro, (0, 0, w, int(7 * esc)), 3)
        self.blocos[k] = img
        return img

    def emocao_agora(self):
        agora = time.time()
        if self.e["desligado"]:
            return "desligado"
        if self.anim and agora < self.anim[1]:
            a = self.anim[0]
            if a in ("feliz", "carga", "oleo", "consertar", "comprou"):
                return "feliz"
            if a in ("carinho",):
                return "amor"
            if a in ("susto", "errou"):
                return "surpreso"
        return humor(self.e)

    def desenha_robo(self, s, cx, chao_y, t, esc=None, olhar=None, mini=False):
        e = self.e
        v, _ = versao(e, time.time())
        if esc is None:
            esc = (0.76, 0.82, 0.88)[v]
        des = e["desligado"]
        emo = self.emocao_agora()
        pintura = e["usando"].get("pintura", "prata")
        tronco, cab, visor = self.corpo_pronto(pintura, esc, des)
        claro, escuro = PINTURAS.get(pintura, PINTURAS["prata"])
        metal, metal_esc = (64, 70, 84), (36, 40, 50)
        anim = self.anim[0] if self.anim and time.time() < self.anim[1] else None
        andando = abs(self.alvo_x - self.rx) > 2 and not mini
        bob = 0 if (des or emo == "sono") else int(round(math.sin(t * (9 if andando else 2.5)) * (1.5 if andando else 1)))
        if anim in ("feliz", "comprou"):
            bob -= int(abs(math.sin(t * 9)) * 5)
        if e["bug"] and not des and random.random() < 0.12:
            cx += random.choice((-3, 3))
        cx = int(cx)
        # sombra
        pygame.draw.ellipse(s, (12, 16, 28), (cx - int(56 * esc), chao_y - 5, int(112 * esc), 10))
        # esteiras: rodas, elos andando e para-lama (6 quadros prontos da animacao)
        fase = int(t * 12) % 6 if (andando or anim == "feliz") else 0
        est = self.esteira_pronta(esc, escuro, fase)
        for lado in (-1, 1):
            s.blit(est, (cx + lado * int(29 * esc) - est.get_width() // 2, chao_y - est.get_height()))
        topo_esteira = chao_y - int(26 * esc)
        # eixo entre as esteiras
        s.fill(metal_esc, (cx - int(16 * esc), topo_esteira - 2, int(32 * esc), int(10 * esc)))
        # tronco
        tr = tronco.get_rect(midbottom=(cx, topo_esteira + bob + 2))
        s.blit(tronco, tr)
        # painel do peito: bateria em LEDs + luzes de status
        pa = pygame.Rect(tr.x + int(8 * esc), tr.y + int(24 * esc), int(36 * esc), int(24 * esc))
        if not des:
            seg = int(math.ceil(e["bateria"] / 25.0))
            pisca = e["bateria"] < 20 and int(t * 3) % 2
            for i in range(4):
                cor = (VERDE if e["bateria"] > 50 else (AMARELO if e["bateria"] > 20 else VERMELHO)) \
                    if i < seg and not pisca else (24, 36, 44)
                s.fill(cor, (pa.x + int(3 * esc) + i * int(8 * esc), pa.y + int(4 * esc), int(6 * esc), int(6 * esc)))
            luzes = (CIANO, VERDE, LARANJA)
            for i, cor in enumerate(luzes):
                on = int(t * 2 + i * 0.7) % 3 == 0
                s.fill(cor if on else (24, 36, 44),
                       (pa.x + int(3 * esc) + i * int(11 * esc), pa.y + int(15 * esc), int(8 * esc), int(3 * esc)))
        # bracos hidraulicos com garra
        aceno = 0
        if anim in ("feliz", "carga", "comprou") or (emo == "feliz" and int(t) % 6 == 0):
            aceno = math.sin(t * 10) * 18
        for lado in (-1, 1):
            ombro = (tr.centerx + lado * (tr.w // 2 + int(3 * esc)), tr.y + int(12 * esc))
            if des:
                ang = 95 if lado > 0 else 85
            elif emo == "triste":
                ang = 82 if lado > 0 else 98
            elif emo == "surpreso":
                ang = -30 if lado > 0 else 210
            else:
                ang = 62 if lado > 0 else 118
            if lado > 0:
                ang -= aceno
            a = math.radians(ang)
            cot = (int(ombro[0] + math.cos(a) * 17 * esc), int(ombro[1] + math.sin(a) * 17 * esc))
            a2 = a + (-0.45 if lado > 0 else 0.45)
            pulso = (int(cot[0] + math.cos(a2) * 15 * esc), int(cot[1] + math.sin(a2) * 15 * esc))
            pygame.draw.line(s, escuro, ombro, cot, max(6, int(10 * esc)))
            pygame.draw.line(s, mistura(claro, (255, 255, 255), 0.3), ombro, cot, 2)   # pistao
            pygame.draw.line(s, metal, cot, pulso, max(5, int(8 * esc)))
            pygame.draw.line(s, (96, 104, 120), cot, pulso, 1)
            pygame.draw.circle(s, escuro, ombro, max(5, int(8 * esc)))
            pygame.draw.circle(s, metal_esc, ombro, max(2, int(3 * esc)))
            pygame.draw.circle(s, metal_esc, cot, max(4, int(6 * esc)))
            pygame.draw.circle(s, metal, cot, max(2, int(3 * esc)))
            pygame.draw.circle(s, metal_esc, pulso, max(3, int(4.5 * esc)))
            # garra de dois dedos (abre quando feliz/acenando)
            abre = 0.55 if (aceno or emo in ("feliz", "surpreso")) else 0.3
            for d in (-abre, abre):
                ad = a2 + d
                meio = (int(pulso[0] + math.cos(ad) * 8 * esc), int(pulso[1] + math.sin(ad) * 8 * esc))
                ponta = (int(meio[0] + math.cos(a2) * 6 * esc), int(meio[1] + math.sin(a2) * 6 * esc))
                cg = LARANJA if not des else CINZA
                pygame.draw.line(s, cg, pulso, meio, max(3, int(4 * esc)))
                pygame.draw.line(s, cg, meio, ponta, max(3, int(4 * esc)))
        # pescoco: cilindro com anel
        pw = int(18 * esc)
        s.fill(metal_esc, (tr.centerx - pw // 2, tr.y - int(11 * esc), pw, int(12 * esc)))
        s.fill(metal, (tr.centerx - pw // 2 - 2, tr.y - int(7 * esc), pw + 4, int(3 * esc)))
        # cabeca
        cr = cab.get_rect(midbottom=(tr.centerx, tr.y - int(10 * esc)))
        if emo == "sono":
            cr.y += 3
        # sensores laterais (no lugar das orelhas)
        for lado in (-1, 1):
            sr = pygame.Rect(0, 0, int(7 * esc), int(22 * esc))
            sr.center = (cr.centerx + lado * (cr.w // 2 + int(3 * esc)), cr.centery)
            ret_arredondado(s, escuro, sr, 3)
            pygame.draw.circle(s, metal_esc, sr.center, max(2, int(2.5 * esc)))
        s.blit(cab, cr)
        vis = visor.move(cr.topleft)
        # sensor no topo: camera (prototipo) ou LIDAR girando (v1.0 em diante); some com chapeu
        if not e["usando"].get("cabeca"):
            luz_ok = not des and not (e["bateria"] < 20 and int(t * 3) % 2)
            cor_led = (VERMELHO if e["bateria"] < 20 else CIANO) if luz_ok else (50, 54, 66)
            if v == 0:
                cam = pygame.Rect(0, 0, int(22 * esc), int(11 * esc))
                cam.midbottom = (cr.centerx, cr.y + 1)
                ret_arredondado(s, escuro, cam, 3)
                pygame.draw.circle(s, (10, 14, 22), (cam.centerx, cam.centery), max(3, int(4 * esc)))
                pygame.draw.circle(s, cor_led, (cam.centerx, cam.centery), max(1, int(1.6 * esc)))
            else:
                base = pygame.Rect(0, 0, int(30 * esc), int(5 * esc))
                base.midbottom = (cr.centerx, cr.y + 1)
                s.fill(metal_esc, base)
                torre = pygame.Rect(0, 0, int(22 * esc), int(10 * esc))
                torre.midbottom = base.midtop
                ret_arredondado(s, (28, 30, 38), torre, 3)
                pygame.draw.line(s, (60, 64, 78), (torre.x + 2, torre.y + 2), (torre.right - 3, torre.y + 2))
                if not des:                    # feixe do laser varrendo
                    fx = torre.x + 2 + int((math.sin(t * 5) * 0.5 + 0.5) * (torre.w - 5))
                    s.fill(cor_led, (fx, torre.centery, 3, 2))
        # Turbo: propulsores e giroflex nos ombros
        if v >= 2:
            for lado in (-1, 1):
                jr = pygame.Rect(0, 0, int(10 * esc), int(26 * esc))
                jr.midtop = (tr.centerx + lado * (tr.w // 2 + int(9 * esc)), tr.y + int(20 * esc))
                ret_arredondado(s, metal, jr, 3)
                s.fill(LARANJA, (jr.x, jr.y + int(4 * esc), jr.w, int(3 * esc)))
                if not des and emo != "sono":
                    ch = pygame.Rect(jr.x + 2, jr.bottom, jr.w - 4, 4 + int(abs(math.sin(t * 20)) * 7))
                    pygame.draw.rect(s, AMARELO, ch)
        # rosto em matriz de LEDs
        if olhar is None:
            olhar = self.olhar
        self.desenha_rosto(s, vis, t, emo, olhar, esc)
        self.desenha_acessorios(s, cr, tr, esc, t)
        return cr

    # padroes 5x5 dos olhos e 9x2 da boca (matriz de LEDs)
    OLHOS = {
        "normal": [".###.", "#####", "#####", "#####", ".###."],
        "pisca": [".....", ".....", "#####", ".....", "....."],
        "feliz": [".....", ".###.", "#...#", "#...#", "....."],
        "triste": [".....", ".....", "#####", "#####", ".###."],
        "sono": [".....", ".....", ".....", "#####", "....."],
        "bug": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
        "amor": ["##.##", "#####", "#####", ".###.", "..#.."],
        "surpreso": [".###.", "#...#", "#...#", "#...#", ".###."],
    }
    BOCAS = {
        "normal": [".........", "..#####.."],
        "feliz": ["#.......#", ".#######."],
        "amor": ["#.......#", ".#######."],
        "triste": [".#######.", "#.......#"],
        "bug": ["#.#.#.#.#", ".#.#.#.#."],
        "surpreso": ["...###...", "...###..."],
        "sono": [".........", "....#...."],
    }

    FALA = [["..#...#..", ".###.###."], [".#.#.#.#.", "#########"], ["...###...", ".#######."],
            ["#..#.#..#", "##.###.##"]]

    def rosto_pronto(self, olho, boca, cor, gx, gy, p, tam, esc):
        """Matriz de LEDs do visor montada uma vez por combinacao (sao ~70 LEDs)."""
        k = ("rosto", olho, boca, cor, gx, gy, p, tam)
        img = self.blocos.get(k)
        if img is not None:
            return img
        img = pygame.Surface(tam, pygame.SRCALPHA, 32)
        img.fill((0, 0, 0, 0))
        lado_led = max(1, p - 1)
        apagado = (14, 34, 52)
        w, h = tam

        def matriz(padrao, x0, y0):
            for j, linha in enumerate(padrao):
                for i, c in enumerate(linha):
                    img.fill(cor if c == "#" else apagado, (x0 + i * p, y0 + j * p, lado_led, lado_led))

        for lado in (-1, 1):
            matriz(self.OLHOS[olho], w // 2 + lado * int(16 * esc) - (5 * p) // 2 + gx * p, int(6 * esc) + gy * p)
        padrao = self.FALA[int(boca[4:])] if boca.startswith("fala") else self.BOCAS[boca]
        matriz(padrao, w // 2 - (9 * p) // 2, h - int(4 * esc) - 2 * p)
        if len(self.blocos) > 160:
            self.blocos.clear()
        self.blocos[k] = img
        return img

    def desenha_rosto(self, s, vis, t, emo, olhar, esc):
        if emo == "desligado":
            return
        luz = self.mj.get("luz") if self.mj else None
        if luz is not None:            # memoria: o visor acende na cor da vez
            cores = (VERMELHO, VERDE, AZUL_PUC_CLARO, AMARELO)
            ret_arredondado(s, mistura(cores[luz], (0, 0, 0), 0.25), vis.inflate(-4, -4), int(4 * esc))
            return
        p = max(2, int(round(4 * esc)))          # passo do LED
        cor = {"bug": VERMELHO, "amor": ROSA}.get(emo, CIANO)
        piscou = emo == "normal" and (t % 4.3) < 0.14
        nome_olho = "pisca" if piscou else (emo if emo in self.OLHOS else "normal")
        if emo == "bug" and int(t * 4) % 2 == 0:
            nome_olho, cor = "normal", CIANO
        gx = int(round(olhar[0] * 1.2))
        gy = int(round(olhar[1] * 0.8))
        boca = emo if emo in self.BOCAS else "normal"
        if time.time() < getattr(self, "fala_ate", 0) and emo not in ("sono", "bug"):
            boca = "fala%d" % (int(t * 8) % 4)       # equalizador: 4 quadros fixos
        rosto = self.rosto_pronto(nome_olho, boca, cor, gx, gy, p, vis.size, esc)
        s.blit(rosto, vis.topleft)
        # linha de varredura passando pelo visor de tempos em tempos
        fase = (t % 5.0) / 0.7
        if fase < 1:
            y = vis.y + int(fase * vis.h)
            pygame.draw.line(s, (40, 96, 130), (vis.x + 2, y), (vis.right - 3, y))

    def desenha_acessorios(self, s, cr, tr, esc, t):
        u = self.e["usando"]
        cab = u.get("cabeca")
        if cab == "bone":
            aba = pygame.Rect(0, 0, int(70 * esc), int(8 * esc))
            aba.midbottom = (cr.centerx + int(12 * esc), cr.y + int(4 * esc))
            ret_arredondado(s, (0, 60, 110), aba, 3)
            topo = pygame.Rect(0, 0, int(62 * esc), int(22 * esc))
            topo.midbottom = (cr.centerx - int(4 * esc), cr.y + int(2 * esc))
            ret_arredondado(s, AZUL_PUC, topo, int(10 * esc))
            txt = self.texto("LSA", self.f_peq_n, (255, 255, 255))
            s.blit(txt, txt.get_rect(center=topo.center))
        elif cab == "cartola":
            aba = pygame.Rect(0, 0, int(64 * esc), int(7 * esc))
            aba.midbottom = (cr.centerx, cr.y + int(3 * esc))
            pygame.draw.rect(s, (20, 20, 26), aba)
            cop = pygame.Rect(0, 0, int(40 * esc), int(34 * esc))
            cop.midbottom = aba.midtop
            pygame.draw.rect(s, (24, 24, 32), cop)
            pygame.draw.rect(s, (190, 40, 60), (cop.x, cop.bottom - int(8 * esc), cop.w, int(5 * esc)))
        elif cab == "coroa":
            base_y = cr.y + int(2 * esc)
            w2 = int(26 * esc)
            pts = [(cr.centerx - w2, base_y), (cr.centerx - w2, base_y - int(14 * esc)),
                   (cr.centerx - w2 // 2, base_y - int(6 * esc)), (cr.centerx, base_y - int(20 * esc)),
                   (cr.centerx + w2 // 2, base_y - int(6 * esc)), (cr.centerx + w2, base_y - int(14 * esc)),
                   (cr.centerx + w2, base_y)]
            pygame.draw.polygon(s, OURO, pts)
            pygame.draw.polygon(s, (180, 130, 30), pts, 1)
            brilho = int(t * 3) % 3
            for i, dx in enumerate((-w2 // 2, 0, w2 // 2)):
                pygame.draw.circle(s, (230, 60, 90) if i != brilho else (255, 200, 220), (cr.centerx + dx, base_y - int(5 * esc)), 2)
        if u.get("rosto") == "oculos":
            y = cr.y + int(24 * esc)
            for lado in (-1, 1):
                lente = pygame.Rect(0, 0, int(26 * esc), int(15 * esc))
                lente.center = (cr.centerx + lado * int(17 * esc), y)
                ret_arredondado(s, (10, 10, 14), lente, 5)
                pygame.draw.line(s, (90, 90, 110), (lente.x + 4, lente.y + 3), (lente.x + 10, lente.y + 3), 2)
            pygame.draw.line(s, (10, 10, 14), (cr.centerx - 4, y - 3), (cr.centerx + 4, y - 3), 3)
        pes = u.get("pescoco")
        if pes == "gravata":
            y = tr.y + int(3 * esc)
            for lado in (-1, 1):
                pygame.draw.polygon(s, (220, 40, 70), [(tr.centerx, y), (tr.centerx + lado * int(13 * esc), y - int(7 * esc)),
                                                       (tr.centerx + lado * int(13 * esc), y + int(7 * esc))])
            pygame.draw.circle(s, (170, 20, 50), (tr.centerx, y), int(4 * esc))
        elif pes == "cachecol":
            faixa = pygame.Rect(0, 0, int(56 * esc), int(10 * esc))
            faixa.midtop = (tr.centerx, tr.y - int(4 * esc))
            ret_arredondado(s, (60, 170, 110), faixa, 4)
            for i in range(0, faixa.w, 8):
                pygame.draw.line(s, (240, 240, 240), (faixa.x + i, faixa.y + 2), (faixa.x + i, faixa.bottom - 3), 2)
            ponta = pygame.Rect(faixa.right - int(16 * esc), faixa.bottom - 2, int(10 * esc), int(18 * esc))
            ret_arredondado(s, (60, 170, 110), ponta, 3)

    # ---- particulas e efeitos
    def efeitos(self, s, dt, t, cr):
        e = self.e
        anim = self.anim[0] if self.anim and time.time() < self.anim[1] else None
        if e["dormindo"] and random.random() < 0.08:
            self.particulas.append(Particula(cr.right - 6, cr.y + 6, 12, -16, 2.5, "z", (160, 170, 255)))
        if anim == "carga" and random.random() < 0.5:
            a = random.uniform(0, 2 * math.pi)
            self.particulas.append(Particula(cr.centerx + math.cos(a) * 60, cr.centery + 30 + math.sin(a) * 40,
                                             0, -20, 0.6, "raio", AMARELO))
        if anim == "oleo" and random.random() < 0.6:
            self.particulas.append(Particula(cr.centerx + random.uniform(-40, 40), cr.y - 10, 0, 90, 0.9, "gota", OURO))
        if anim == "carinho" and random.random() < 0.3:
            self.particulas.append(Particula(cr.centerx + random.uniform(-30, 30), cr.y, random.uniform(-10, 10),
                                             -40, 1.2, "coracao", ROSA))
        if anim == "consertar":
            a = math.sin(t * 12) * 0.6
            x, y = cr.right + 16, cr.centery + 10
            self.poe_icone("chave", x + math.cos(a) * 6, y + math.sin(a) * 6, (200, 205, 215), 0.6, sup=s)
            if random.random() < 0.4:
                self.particulas.append(Particula(x - 10, y, random.uniform(-50, 50), random.uniform(-60, -10),
                                                 0.4, "faisca", AMARELO))
        if e["oleo"] < 25 and not e["desligado"]:
            random.seed(3)
            for i in range(5):
                pygame.draw.circle(s, (150, 80, 40), (cr.centerx - 26 + random.randint(0, 52),
                                                      cr.bottom + 16 + random.randint(0, 34)), 3)
            random.seed()
        vivas = []
        for p in self.particulas:
            p.vida -= dt
            if p.vida <= 0:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.tipo in ("peca", "confete"):
                p.vy += 160 * dt
            vivas.append(p)
            if p.tipo == "z":
                self.escreve("z" if int(p.vida * 3) % 2 else "Z", self.f_med, p.cor, (int(p.x), int(p.y)), sup=s)
            elif p.tipo == "confete":
                s.fill(p.cor, (int(p.x), int(p.y), 4, 3))
            elif p.tipo == "faisca":
                s.fill(p.cor, (int(p.x), int(p.y), 2, 2))
            else:
                self.poe_icone(p.tipo, p.x, p.y, p.cor, 0.3, sup=s)
        self.particulas = vivas[-60:]

    def fala_balao(self, s, cr):
        if time.time() > self.fala_ate or not self.fala:
            return
        linhas = quebra(self.fala, self.f_peq_n, 132)[:2]
        larg = max(self.f_peq_n.size(l)[0] for l in linhas) + 16
        alt = 15 * len(linhas) + 10
        if cr.centerx < CENA.w // 2:
            x = min(cr.right + 6, CENA.w - larg - 4)
            ponta = [(x + 2, cr.y + 22), (x + 14, cr.y + 8), (x + 22, cr.y + 12)]
        else:
            x = max(4, cr.x - larg - 6)
            ponta = [(x + larg - 2, cr.y + 22), (x + larg - 14, cr.y + 8), (x + larg - 22, cr.y + 12)]
        y = max(CENA.y + 4, cr.y - 14)
        caixa = pygame.Rect(x, y, larg, alt)
        ret_arredondado(s, (8, 12, 24), caixa.move(0, 2), 9)
        ret_arredondado(s, (255, 255, 255), caixa, 9)
        pygame.draw.polygon(s, (255, 255, 255), ponta)
        for i, l in enumerate(linhas):
            self.escreve(l, self.f_peq_n, CAB_TXT, (caixa.centerx, caixa.y + 5 + i * 15), "centro", s)

    # ---- partes fixas da interface
    def desenha_topo(self, s, agora):
        s.fill(CAB, (0, 0, W, TOPO))
        for x in range(0, W, 4):
            s.fill(mistura(AZUL_PUC, AZUL_PUC_CLARO, x / W), (x, TOPO, 4, 2))
        x = 8
        if self.logo:
            s.blit(self.logo, (x, 9))
            x += self.logo.get_width() + 6
        if self.pucrs:
            s.blit(self.pucrs, (x, 12))
            x += self.pucrs.get_width() + 12
        pygame.draw.line(s, (220, 226, 236), (x - 6, 6), (x - 6, TOPO - 6))
        larg = self.escreve("C-2", self.f_gra, CAB_TXT, (x, 5), sup=s)
        _, nomev = versao(self.e, agora)
        chip = self.texto(nomev, self.f_peq_n, (255, 255, 255))
        cr = pygame.Rect(x + larg + 8, 10, chip.get_width() + 12, 17)
        ret_arredondado(s, LARANJA, cr, 8)
        s.blit(chip, (cr.x + 6, cr.y + 1))
        # pecas e idade
        txt = "%d" % self.e.get("pecas", 0)
        lt = self.escreve(txt, self.f_med, CAB_TXT, (W - 10, 9), "dir", s)
        self.poe_icone("peca", W - 22 - lt, 18, OURO, 0.4, sup=s)
        idade = idade_txt(self.e, agora) if agora > RELOGIO_OK else "--"
        self.escreve("idade " + idade, self.f_peq, CAB_CINZA, (W - 52 - lt, 11), "dir", s)

    def desenha_painel(self, s):
        r = PAINEL
        ret_gradiente(s, r, (26, 38, 64), (16, 24, 42), 0)
        pygame.draw.line(s, (40, 58, 92), (r.x, r.y), (r.x, r.bottom))
        emo = humor(self.e)
        cor = {"feliz": VERDE, "normal": CIANO, "triste": LARANJA, "bug": VERMELHO, "sono": ROXO,
               "desligado": CINZA}[emo]
        pygame.draw.circle(s, cor, (r.x + 14, r.y + 15), 5)
        self.escreve(humor_txt(self.e), self.f_med, BRANCO, (r.x + 25, r.y + 6), sup=s)
        y = r.y + 30
        for chave, nome, ic, corp in STATS:
            val = self.e[chave]
            self.poe_icone(ic, r.x + 16, y + 11, corp, 0.42, sup=s)
            self.escreve(nome, self.f_peq, CINZA, (r.x + 32, y - 1), sup=s)
            self.escreve("%d%%" % round(val), self.f_peq_n, BRANCO, (r.right - 10, y - 1), "dir", s)
            barra = pygame.Rect(r.x + 32, y + 14, r.w - 42, 8)
            ret_arredondado(s, (10, 16, 30), barra, 4)
            c = VERDE if val > 50 else (AMARELO if val > 20 else VERMELHO)
            larg = int(barra.w * val / 100.0)
            if larg >= 8:
                ret_gradiente(s, (barra.x, barra.y, larg, barra.h), mistura(c, (255, 255, 255), 0.25), c, 4)
            y += 33
        if self.e["bug"] and not self.e["desligado"]:
            self.poe_icone("bug", r.x + 16, y + 6, VERMELHO, 0.36, sup=s)
            self.escreve("Bug detectado!", self.f_peq_n, VERMELHO, (r.x + 30, y), sup=s)
        elif time.time() < RELOGIO_OK:
            self.escreve("acertando relógio...", self.f_peq, CINZA, (r.x + 12, y), sup=s)

    def desenha_botao(self, s, b, apertado=False, focado=False):
        k = (b.ret.topleft, b.ret.size, b.chave, b.rotulo, b.icone, b.cor, b.ativo, b.sub, apertado)
        img = self.blocos.get(k)
        if img is None:
            img = pygame.Surface(b.ret.size)
            img.fill((14, 20, 36))
            r = pygame.Rect((0, 0), b.ret.size)
            if b.ativo:
                ret_gradiente(img, r, GRAD_CIMA_ON if apertado else GRAD_CIMA, GRAD_BAIXO_ON if apertado else GRAD_BAIXO, 10)
                ret_arredondado(img, mistura(BORDA, b.cor, 0.3), r, 10, 1)
            else:
                ret_arredondado(img, (24, 30, 44), r, 10)
            cor = b.cor if b.ativo else (70, 78, 96)
            corl = BRANCO if b.ativo else (90, 98, 116)
            if b.icone and r.h >= 80:       # cartao grande (escolha de jogo)
                pygame.draw.circle(img, mistura(GRAD_CIMA, cor, 0.18), (r.centerx, int(r.h * 0.36)), 30)
                self.poe_icone(b.icone, r.centerx, int(r.h * 0.36), cor, 0.85, sup=img)
                self.escreve(b.rotulo, self.f_med, corl, (r.centerx, r.h - 44), "centro", img)
            elif b.icone and r.h >= 50:
                self.poe_icone(b.icone, r.centerx, 18, cor, 0.5, sup=img)
                self.escreve(b.rotulo, self.f_peq_n, corl, (r.centerx, r.h - 20), "centro", img)
            elif b.icone:
                ic = self.icone(b.icone, cor, 0.42)
                tw = self.texto(b.rotulo, self.f_med, corl).get_width()
                x0 = r.centerx - (tw + ic.get_width() + 4) // 2
                img.blit(ic, (x0, r.centery - ic.get_height() // 2))
                self.escreve(b.rotulo, self.f_med, corl, (x0 + ic.get_width() + 4, r.centery - 10), sup=img)
            elif b.sub:
                self.escreve(b.rotulo, self.f_med, corl, (r.centerx, 8), "centro", img)
            else:
                self.escreve(b.rotulo, self.f_med, corl, (r.centerx, r.centery - 10), "centro", img)
            if b.sub:
                self.escreve(b.sub, self.f_peq, b.cor if b.chave.startswith("item:") else CINZA,
                             (r.centerx, r.h - (24 if r.h >= 80 else 19)), "centro", img)
            if len(self.blocos) > 120:
                self.blocos.clear()
            self.blocos[k] = img
        s.blit(img, b.ret)
        if focado:
            ret_arredondado(s, LARANJA, b.ret.inflate(2, 2), 11, 2)

    # ---- botoes de cada tela
    def botoes(self):
        e = self.e
        m = self.modo
        if m == "principal":
            dormindo = e["dormindo"]
            des = e["desligado"]
            itens = [("carregar", "Carregar", "raio", AMARELO, True),
                     ("oleo", "Óleo", "gota", OURO, not des),
                     ("consertar", "Consertar", "chave", (200, 205, 215), not des),
                     ("dormir", "Acordar" if dormindo else "Dormir", "sol" if dormindo else "lua", ROXO, not des),
                     ("jogos", "Jogar", "controle", VERDE, not des),
                     ("oficina", "Oficina", "engrenagem", CIANO, True)]
            bw = 76
            return [Botao((4 + i * (bw + 3), BARRA.y + 4, bw, 50), k, rot, ic, cor, ativo)
                    for i, (k, rot, ic, cor, ativo) in enumerate(itens)]
        if m == "jogos":
            out = []
            jogos = [("adivinha", "Adivinha", "olho", CIANO, "pra que lado ele olha?"),
                     ("memoria", "Memória", "estrela", AMARELO, "repita as luzes"),
                     ("pega", "Pega-peças", "peca", OURO, "fuja dos bugs")]
            for i, (k, rot, ic, cor, sub) in enumerate(jogos):
                out.append(Botao((10 + i * 156, 60, 148, 118), k, rot, ic, cor, sub=sub))
            out.append(Botao((10, 226, 140, 40), "voltar", "Voltar", "voltar", BRANCO))
            return out
        if m == "oficina":
            out = []
            for i, (k, nome, preco, lugar) in enumerate(LOJA):
                c, l = i % 3, i // 3
                tem = k in e["itens"]
                usando = self.usando_item(k)
                sub = "usando" if usando else ("guardado" if tem else "%d peças" % preco)
                out.append(Botao((10 + c * 156, 46 + l * 58, 148, 52), "item:" + k, nome, None,
                                 VERDE if usando else (BRANCO if tem else OURO), sub=sub))
            out.append(Botao((10, 226, 140, 40), "voltar", "Voltar", "voltar", BRANCO))
            out.append(Botao((330, 226, 140, 40), "conquistas", "Conquistas", "estrela", AMARELO))
            return out
        if m == "conquistas":
            return [Botao((10, 226, 140, 40), "oficina", "Voltar", "voltar", BRANCO)]
        if m == "adivinha":
            return [Botao((4, BARRA.y + 4, 234, 50), "esq", "Esquerda", "seta_e", CIANO),
                    Botao((242, BARRA.y + 4, 234, 50), "dir", "Direita", "seta_d", CIANO)]
        if m == "memoria":
            cores = (VERMELHO, VERDE, AZUL_PUC_CLARO, AMARELO)
            return [Botao((4 + i * 118, BARRA.y + 4, 114, 50), "pad%d" % i, "", None, cores[i]) for i in range(4)]
        if m == "pega":
            return []
        return []

    def usando_item(self, k):
        u = self.e["usando"]
        if k.startswith("p_"):
            return u.get("pintura") == k[2:]
        return k in u.values()

    # ---- acoes
    def acao(self, chave):
        e = self.e
        agora = time.time()
        if self.modo == "principal":
            if chave in ("jogos", "oficina"):
                if chave == "jogos" and e["desligado"]:
                    return self.recusa()
                if chave == "jogos" and e["bateria"] < 10:
                    self.diz("Sem energia pra jogar...")
                    self.som.toca("triste")
                    return
                self.modo, self.foco = chave, (0 if self.foco is not None else None)
                self.som.toca("bip")
                return
            if e["desligado"] and chave != "carregar":
                return self.recusa()
            if e["dormindo"] and chave != "dormir":
                e["dormindo"] = False
                self.diz("Hã? Acordei!")
            if chave == "carregar":
                if e["desligado"]:
                    e["desligado"] = False
                    e["bateria"] = 30.0
                    e["alegria"] = limita(e["alegria"] - 10)
                    self.diz("Reiniciando... C-2 online!", 4)
                elif e["bateria"] > 95:
                    self.diz("Já tô com a bateria cheia!")
                    self.som.toca("bip")
                    return
                else:
                    e["bateria"] = limita(e["bateria"] + 30)
                    self.diz("Recarregando... zzzt!")
                self.alvo_x = 70
                self.anim = ("carga", agora + 2.5)
                self.som.toca("carga")
                self.conta("carregar")
            elif chave == "oleo":
                if e["oleo"] > 95:
                    self.diz("Já tô bem lubrificado!")
                    self.som.toca("bip")
                    return
                e["oleo"] = limita(e["oleo"] + 40)
                e["alegria"] = limita(e["alegria"] + 3)
                self.anim = ("oleo", agora + 2)
                self.diz("Aaah, que óleo bom!")
                self.som.toca("feliz")
                self.conta("oleo")
            elif chave == "consertar":
                if not e["bug"] and e["saude"] > 95:
                    self.diz("Diagnóstico: tudo OK!")
                    self.som.toca("bip")
                    return
                if e["bug"]:
                    self.conta("consertos")
                e["bug"] = False
                e["saude"] = limita(e["saude"] + 35)
                e["bateria"] = limita(e["bateria"] - 3)
                self.anim = ("consertar", agora + 2.5)
                self.diz("Bug corrigido! Obrigado!")
                self.som.toca("feliz")
            elif chave == "dormir":
                e["dormindo"] = not e["dormindo"]
                if e["dormindo"]:
                    e["dormiu_em"] = agora
                    self.diz("Entrando em modo descanso...")
                else:
                    self.diz("Bom dia! Sistemas online!")
                self.som.toca("bip")
            self.confere_conquistas()
            salvar(e)
        elif self.modo == "jogos":
            if chave == "voltar":
                self.modo = "principal"
            else:
                self.comeca_minijogo(chave)
        elif self.modo == "oficina":
            if chave == "voltar":
                self.modo = "principal"
            elif chave == "conquistas":
                self.modo = "conquistas"
            elif chave.startswith("item:"):
                self.item(chave[5:])
        elif self.modo == "conquistas":
            self.modo = "oficina"
        elif self.modo == "adivinha":
            self.palpite(-1 if chave == "esq" else 1)
        elif self.modo == "memoria":
            self.pad(int(chave[3:]))

    def recusa(self):
        self.som.toca("erro")
        self.diz("... (desligado: precisa carregar)")

    def item(self, k):
        e = self.e
        nome, preco, lugar = [(n, p, l) for kk, n, p, l in LOJA if kk == k][0]
        if k not in e["itens"]:
            if e["pecas"] < preco:
                self.som.toca("erro")
                self.toast = ("Faltam %d peças para %s" % (preco - e["pecas"], nome), "peca", time.time() + 2.5)
                return
            e["pecas"] -= preco
            e["itens"].append(k)
            self.som.toca("compra")
            self.anim = ("comprou", time.time() + 2)
            self.toast = ("Comprou: " + nome + "!", "engrenagem", time.time() + 2.5)
        u = e["usando"]
        if lugar == "pintura":
            u["pintura"] = "prata" if u.get("pintura") == k[2:] else k[2:]
        elif u.get(lugar) == k:
            del u[lugar]
        else:
            u[lugar] = k
        self.confere_conquistas()
        salvar(e)

    # ---- minijogos
    def comeca_minijogo(self, k):
        self.e["bateria"] = limita(self.e["bateria"] - 4)
        self.conta("partidas")
        self.particulas = []
        self.foco = 0 if self.foco is not None else None
        agora = time.time()
        if k == "adivinha":
            self.modo = "adivinha"
            self.mj = {"rodada": 1, "acertos": 0, "olhar": 0, "fase": "espera", "ate": agora}
            self.diz("Pra que lado eu vou olhar?", 3)
        elif k == "memoria":
            self.modo = "memoria"
            self.mj = {"seq": [random.randint(0, 3)], "pos": 0, "fase": "mostra", "i": 0, "ate": agora + 1.0,
                       "luz": None, "nivel": 1}
            self.diz("Preste atenção nas luzes!", 2)
        elif k == "pega":
            self.modo = "pega"
            self.mj = {"x": W / 2.0, "alvo": W / 2.0, "itens": [], "pegou": 0, "vidas": 3, "fim": agora + 30,
                       "prox": agora + 0.6, "dir": 0}
        self.som.toca("bip")

    def termina_minijogo(self, pecas, frase):
        self.modo = "principal"
        self.foco = 0 if self.foco is not None else None
        self.mj = None
        self.e["alegria"] = limita(self.e["alegria"] + 8 + pecas)
        self.diz(frase, 4)
        self.anim = ("feliz", time.time() + 2.5) if pecas else None
        self.ganha(pecas, 150, 120)
        self.confere_conquistas()
        salvar(self.e)

    def palpite(self, lado):
        m = self.mj
        if m["fase"] != "espera":
            return
        m["olhar"] = random.choice((-1, 1))
        if m["olhar"] == lado:
            m["acertos"] += 1
            self.diz("Acertou!")
            self.som.toca("moeda")
            self.anim = ("feliz", time.time() + 1)
        else:
            self.diz("Errou! Hehe")
            self.som.toca("erro")
            self.anim = ("errou", time.time() + 1)
        m["fase"] = "mostra"
        m["ate"] = time.time() + 1.3

    def passo_adivinha(self):
        m = self.mj
        if m["fase"] == "mostra" and time.time() > m["ate"]:
            m["rodada"] += 1
            m["olhar"] = 0
            if m["rodada"] > 5:
                a = m["acertos"]
                self.termina_minijogo(a * 3, ("Você ganhou! %d de 5!" if a >= 3 else "%d de 5... foi legal!") % a)
                return
            m["fase"] = "espera"
            self.diz("Pra que lado eu vou olhar?", 3)

    def pad(self, i):
        m = self.mj
        if m["fase"] != "vez":
            return
        self.som.toca("pad%d" % i)
        m["luz"] = i
        m["apaga"] = time.time() + 0.25
        if m["seq"][m["pos"]] != i:
            n = m["nivel"] - 1
            r = self.e["recordes"]
            r["memoria"] = max(r.get("memoria", 0), n)
            self.som.toca("erro")
            self.termina_minijogo(n * 2, "Errei a conta! Nível %d." % n if n else "Ops! Tenta de novo?")
            return
        m["pos"] += 1
        if m["pos"] >= len(m["seq"]):
            m["nivel"] += 1
            m["seq"].append(random.randint(0, 3))
            m["fase"] = "mostra"
            m["i"] = 0
            m["ate"] = time.time() + 0.9
            self.diz("Nível %d!" % m["nivel"], 1.5)

    def passo_memoria(self):
        m = self.mj
        agora = time.time()
        if m["fase"] == "mostra":
            if agora > m["ate"]:
                if m["luz"] is not None:
                    m["luz"] = None
                    m["ate"] = agora + 0.15
                elif m["i"] < len(m["seq"]):
                    m["luz"] = m["seq"][m["i"]]
                    self.som.toca("pad%d" % m["luz"])
                    m["i"] += 1
                    m["ate"] = agora + max(0.3, 0.55 - 0.02 * m["nivel"])
                else:
                    m["fase"] = "vez"
                    m["pos"] = 0
                    self.diz("Sua vez!", 1.5)
        elif m.get("apaga") and agora > m["apaga"]:
            m["luz"] = None
            m["apaga"] = 0

    def passo_pega(self, dt):
        m = self.mj
        agora = time.time()
        vel = 260
        if m["dir"]:
            m["alvo"] = m["x"] + m["dir"] * 60
        d = m["alvo"] - m["x"]
        m["x"] += max(-vel * dt, min(vel * dt, d))
        m["x"] = max(30, min(W - 30, m["x"]))
        if agora > m["prox"]:
            resto = m["fim"] - agora
            m["prox"] = agora + max(0.35, 0.8 - (30 - resto) * 0.012)
            tipo = random.choice(("peca", "peca", "peca", "ouro", "bug", "bug"))
            m["itens"].append([random.uniform(20, W - 20), CENA.y + 4, tipo, random.uniform(70, 110) + (30 - resto) * 3])
        vivos = []
        for it in m["itens"]:
            it[1] += it[3] * dt
            if it[1] > 232 and abs(it[0] - m["x"]) < 30 and it[1] < 262:
                if it[2] == "bug":
                    m["vidas"] -= 1
                    self.som.toca("dano")
                    self.particulas.append(Particula(it[0], it[1], 0, -30, 0.6, "bug", VERMELHO))
                else:
                    n = 3 if it[2] == "ouro" else 1
                    m["pegou"] += n
                    self.som.toca("moeda")
                    self.particulas.append(Particula(it[0], it[1], 0, -40, 0.5, "peca", OURO))
                continue
            if it[1] < H:
                vivos.append(it)
        m["itens"] = vivos
        if m["vidas"] <= 0 or agora > m["fim"]:
            r = self.e["recordes"]
            novo = m["pegou"] > r.get("pega", 0)
            r["pega"] = max(r.get("pega", 0), m["pegou"])
            self.termina_minijogo(m["pegou"], ("Recorde! %d peças!" if novo else "Pegamos %d peças!") % m["pegou"])

    # ---- desenho de cada tela
    def desenha(self, t, dt, agora):
        s = self.tela
        chave = (self.modo, int(agora // 30), self.foco, self.e.get("pecas"), self.toast is not None,
                 tuple(round(self.e[k]) for k in ("bateria", "alegria", "oleo", "saude")), self.e["bug"],
                 self.e["dormindo"], self.e["desligado"], tuple(sorted(self.e["usando"].items())))
        refaz = chave != self.chave_ui
        self.chave_ui = chave
        if self.modo in ("principal", "adivinha", "memoria"):
            if refaz:
                self.desenha_topo(s, agora)
                self.desenha_painel(s)
                s.fill((14, 20, 36), (0, CENA.bottom, W, H - CENA.bottom))
                bs = self.botoes()
                for i, b in enumerate(bs):
                    self.desenha_botao(s, b, False, i == self.foco)
                if self.modo == "adivinha":
                    m = self.mj
                    self.escreve("Rodada %d/5 · acertos %d" % (min(m["rodada"], 5), m["acertos"]), self.f_peq_n,
                                 AMARELO, (PAINEL.centerx, PAINEL.bottom - 18), "centro", s)
                elif self.modo == "memoria":
                    self.escreve("Nível %d" % self.mj["nivel"], self.f_peq_n, AMARELO,
                                 (PAINEL.centerx, PAINEL.bottom - 18), "centro", s)
            if self.modo == "memoria":
                luz = self.mj.get("luz")
                cores = (VERMELHO, VERDE, AZUL_PUC_CLARO, AMARELO)
                for i, b in enumerate(self.botoes()):
                    c = cores[i] if luz == i else mistura(cores[i], (0, 0, 0), 0.55)
                    ret_arredondado(s, c, b.ret, 10)
                    if i == self.foco:
                        ret_arredondado(s, BRANCO, b.ret.inflate(2, 2), 11, 2)
                    self.escreve("K%d" % (i + 1), self.f_peq_n, (255, 255, 255), (b.ret.centerx, b.ret.centery - 7),
                                 "centro", s)
            # cena
            s.blit(self.monta_fundo_cena(), CENA)
            s.set_clip(CENA)
            olhar = self.olhar
            if self.modo == "adivinha" and self.mj["olhar"]:
                olhar = (self.mj["olhar"] * 1.6, 0)
            cr = self.desenha_robo(s, self.rx, CHAO_Y, t, olhar=olhar)
            self.efeitos(s, dt, t, cr)
            self.fala_balao(s, cr)
            s.set_clip(None)
            self.desenha_toast(s)
            if refaz:
                pygame.display.flip()
            else:
                areas = [CENA]
                if self.modo == "memoria":
                    areas.append(BARRA)
                if self.toast:
                    areas.append(pygame.Rect(0, 0, W, TOPO + 2))
                pygame.display.update(areas)
        elif self.modo == "pega":
            self.desenha_pega(s, t, dt, agora)
            pygame.display.flip()
        else:
            if refaz:
                self.desenha_topo(s, agora)
                s.fill((14, 20, 36), (0, TOPO + 2, W, H - TOPO - 2))
                for y in range(TOPO + 2, H, 24):
                    pygame.draw.line(s, (20, 30, 50), (0, y), (W, y))
                if self.modo == "jogos":
                    self.escreve("Escolha um jogo", self.f_med, BRANCO, (W // 2, 44), "centro", s)
                    self.escreve("Cada partida gasta um pouco de bateria e dá peças.", self.f_peq, CINZA,
                                 (W // 2, 196), "centro", s)
                elif self.modo == "conquistas":
                    self.desenha_conquistas(s)
                elif self.modo == "oficina":
                    self.escreve("Toque para comprar ou usar", self.f_peq, CINZA, (W // 2, 240), "centro", s)
                for i, b in enumerate(self.botoes()):
                    self.desenha_botao(s, b, False, i == self.foco)
                self.desenha_toast(s)
                pygame.display.flip()
            elif self.toast:
                self.desenha_toast(s)
                pygame.display.update(pygame.Rect(0, 0, W, TOPO + 2))

    def desenha_conquistas(self, s):
        feitas = self.e["conquistas"]
        self.escreve("Conquistas  %d/%d" % (len(feitas), len(CONQUISTAS)), self.f_med, BRANCO, (14, 44), sup=s)
        for i, (k, nome, desc) in enumerate(CONQUISTAS):
            c, l = i % 2, i // 2
            r = pygame.Rect(10 + c * 234, 66 + l * 31, 226, 28)
            ok = k in feitas
            ret_arredondado(s, (30, 46, 76) if ok else (22, 28, 42), r, 8)
            self.poe_icone("estrela" if ok else "cadeado", r.x + 15, r.centery, AMARELO if ok else (80, 88, 106), 0.38, sup=s)
            self.escreve(nome, self.f_peq_n, BRANCO if ok else CINZA, (r.x + 30, r.y + 1), sup=s)
            self.escreve(desc, self.f_peq, CINZA, (r.x + 30, r.y + 14), sup=s)

    def desenha_toast(self, s):
        if not self.toast:
            return
        txt, ic, fim = self.toast
        if time.time() > fim:
            self.toast = None
            self.chave_ui = None
            return
        larg = self.texto(txt, self.f_med, CAB_TXT).get_width() + 44
        r = pygame.Rect(0, 0, larg, 30)
        r.midtop = (W // 2, 3)
        ret_arredondado(s, (255, 244, 210), r, 12)
        ret_arredondado(s, OURO, r, 12, 2)
        self.poe_icone(ic, r.x + 18, r.centery, (200, 140, 20), 0.4, sup=s)
        self.escreve(txt, self.f_med, CAB_TXT, (r.x + 32, r.y + 6), sup=s)

    def desenha_pega(self, s, t, dt, agora):
        m = self.mj
        if m.get("fundo") is None:        # montado uma vez por partida
            f = pygame.Surface((W, H))
            f.blit(self.monta_fundo_cena(), (0, CENA.y), pygame.Rect(0, 0, CENA.w, CENA.h))
            f.blit(self.monta_fundo_cena(), (CENA.w, CENA.y), pygame.Rect(120, 0, W - CENA.w, CENA.h))
            ret_gradiente(f, (0, CENA.bottom, W, H - CENA.bottom), (58, 66, 92), (34, 40, 60), 0)
            self.desenha_topo(f, agora)
            x = 8 + (self.logo.get_width() + 6 if self.logo else 0) + (self.pucrs.get_width() + 12 if self.pucrs else 0)
            f.fill(CAB, (x, 0, W - x, TOPO))
            self.escreve("Pega-peças", self.f_gra, CAB_TXT, (x, 5), sup=f)
            m["fundo"] = f
        s.blit(m["fundo"], (0, 0))
        # placar no topo, a direita
        caixa = pygame.Rect(W - 186, 2, 180, 32)
        self.poe_icone("peca", caixa.x + 14, caixa.centery, OURO, 0.4, sup=s)
        self.escreve("%d" % m["pegou"], self.f_gra, CAB_TXT, (caixa.x + 28, caixa.y + 3), sup=s)
        for i in range(3):
            self.poe_icone("coracao", caixa.x + 90 + i * 20, caixa.centery, ROSA if i < m["vidas"] else (200, 200, 210), 0.36, sup=s)
        resto = max(0, int(m["fim"] - agora))
        self.escreve("%ds" % resto, self.f_med, CAB_TXT, (caixa.right - 2, caixa.y + 8), "dir", s)
        for x, y, tipo, _ in m["itens"]:
            if tipo == "bug":
                self.poe_icone("bug", x, y, VERMELHO, 0.55, sup=s)
            else:
                self.poe_icone("peca", x, y, OURO if tipo == "ouro" else (190, 200, 215), 0.5 if tipo == "ouro" else 0.4, sup=s)
        self.desenha_robo(s, m["x"], H - 4, t, esc=0.42, olhar=((m["alvo"] - m["x"]) / 60.0, -1), mini=True)
        self.efeitos(s, dt, t, pygame.Rect(int(m["x"]) - 20, H - 60, 40, 30))
        self.escreve("toque onde ir · K3/K4 movem", self.f_peq, (200, 210, 230), (W - 8, H - 16), "dir", s)

    # ---- comportamento livre do robo
    def vida_robo(self, dt, agora):
        e = self.e
        if e["desligado"] or e["dormindo"] or self.modo != "principal":
            self.alvo_x = self.rx
        elif agora > self.prox_passeio:
            self.prox_passeio = agora + random.uniform(6, 14)
            if not (self.anim and agora < self.anim[1]):
                self.alvo_x = random.uniform(70, 230)
        d = self.alvo_x - self.rx
        self.rx += max(-40 * dt, min(40 * dt, d))
        if agora > self.prox_olhar:
            self.prox_olhar = agora + random.uniform(1.5, 4)
            self.olhar_alvo = [random.choice((-1, -0.5, 0, 0, 0.5, 1)), random.choice((-1, 0, 0, 1))]
            if abs(d) > 2:
                self.olhar_alvo = [1 if d > 0 else -1, 0]
        for i in (0, 1):
            self.olhar[i] += (self.olhar_alvo[i] - self.olhar[i]) * min(1, dt * 8)

    def toque(self, pos):
        self.som.toca("toque")
        if self.modo == "pega":
            self.mj["alvo"] = float(pos[0])
            self.mj["dir"] = 0
            return
        for b in self.botoes():
            if b.ret.collidepoint(pos):
                if b.ativo:
                    self.aperta(b)
                    self.acao(b.chave)
                else:
                    self.recusa()
                return
        if self.modo == "principal" and CENA.collidepoint(pos):
            e = self.e
            dx = (pos[0] - self.rx) / 60.0
            dy = (pos[1] - 120) / 60.0
            self.olhar_alvo = [max(-1.5, min(1.5, dx)), max(-1, min(1, dy))]
            self.prox_olhar = time.time() + 2
            if abs(pos[0] - self.rx) < 50 and pos[1] > 70:
                if e["desligado"]:
                    self.diz("... (desligado: precisa carregar)")
                elif e["dormindo"]:
                    self.diz("Zzz... (me deixa dormir)")
                else:
                    agora = time.time()
                    if agora - self.carinho_em > 3:
                        e["alegria"] = limita(e["alegria"] + 1)
                        self.carinho_em = agora
                    self.anim = ("carinho", agora + 1.5)
                    self.diz(random.choice(["Hihi, cócegas!", "Bip! <3", "Oi!", "Beep boop!", "Gostei!"]))
                    self.som.toca("bip")
            else:
                self.anim = ("susto", time.time() + 0.6) if random.random() < 0.2 else self.anim

    def aperta(self, b):
        self.desenha_botao(self.tela, b, True)
        pygame.display.update(b.ret)
        pygame.time.wait(60)
        self.chave_ui = None

    def volta(self):
        if self.modo == "conquistas":
            self.modo = "oficina"
        elif self.modo in ("jogos", "oficina"):
            self.modo = "principal"
        elif self.modo in ("adivinha", "memoria", "pega"):
            self.modo = "principal"
            self.mj = None
            self.diz("Jogo cancelado.", 2)
        else:
            return False
        self.foco = 0 if self.foco is not None else None
        return True

    def navega(self, t):
        """t: cima/baixo/esq/dir/ok/voltar/sair. Devolve False para sair do C-2."""
        if t == "sair":
            return False
        if self.modo == "pega":
            if t in ("esq", "dir"):
                self.mj["dir"] = -1 if t == "esq" else 1
                self.mj["dir_em"] = time.time()
            elif t in ("voltar", "voltar_placa"):
                self.volta()
            return True
        if self.modo == "adivinha" and t in ("esq", "dir"):
            self.toque(self.botoes()[0 if t == "esq" else 1].ret.center)
            return True
        if t == "voltar":                 # Esc do teclado: na tela principal sai do C-2
            return self.volta()
        if t == "voltar_placa":           # K6: so volta, nunca sai
            self.volta()
            return True
        bs = self.botoes()
        if not bs:
            return True
        if self.modo == "memoria" and t in ("cima", "baixo", "esq", "dir"):
            self.toque(bs[{"cima": 0, "baixo": 1, "esq": 2, "dir": 3}[t]].ret.center)
            return True
        if self.foco is None:
            self.foco = 0
            return True
        colunas = {"principal": 6, "jogos": 3, "oficina": 3, "adivinha": 2, "conquistas": 1}.get(self.modo, 1)
        if t == "ok":
            b = bs[self.foco % len(bs)]
            self.toque(b.ret.center)
        elif t in ("esq", "dir"):
            self.foco = (self.foco + (1 if t == "dir" else -1)) % len(bs)
        elif t in ("cima", "baixo"):
            self.foco = (self.foco + (colunas if t == "baixo" else -colunas)) % len(bs)
        return True

    # ---- loop
    def roda(self):
        relogio = pygame.time.Clock()
        proxima_fala = time.time() + 20
        teclas = {pygame.K_UP: "cima", pygame.K_DOWN: "baixo", pygame.K_LEFT: "esq", pygame.K_RIGHT: "dir",
                  pygame.K_RETURN: "ok", pygame.K_KP_ENTER: "ok", pygame.K_SPACE: "ok",
                  pygame.K_ESCAPE: "voltar", pygame.K_BACKSPACE: "voltar", pygame.K_q: "sair"}
        placa = {ui.K_UP: "cima", ui.K_DOWN: "baixo", ui.K_LEFT: "esq", ui.K_RIGHT: "dir",
                 ui.K_MENU: "ok", ui.K_BACK: "voltar_placa", ui.K_K7: "sair", ui.K_HOME: "sair"}
        ultimo = time.time()
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return
                if ev.type == pygame.KEYDOWN:
                    if self.modo == "pega" and ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                        self.mj["dir"] = -1 if ev.key == pygame.K_LEFT else 1
                        self.mj["dir_em"] = time.time() + 3600
                    elif ev.key in teclas:
                        if not self.navega(teclas[ev.key]):
                            return
                    elif pygame.K_1 <= ev.key <= pygame.K_6:
                        bs = self.botoes()
                        i = ev.key - pygame.K_1
                        if i < len(bs):
                            self.toque(bs[i].ret.center)
                elif ev.type == pygame.KEYUP and self.modo == "pega" and ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    self.mj["dir"] = 0
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self.toque(ev.pos)
                elif ev.type == pygame.MOUSEMOTION and self.modo == "pega" and ev.buttons[0]:
                    self.mj["alvo"] = float(ev.pos[0])
            for cod in self.placa.le():
                if cod in placa and not self.navega(placa[cod]):
                    return
            agora = time.time()
            dt = min(0.2, agora - ultimo)
            ultimo = agora
            self.atualiza_tempo()
            if self.modo == "adivinha":
                self.passo_adivinha()
            elif self.modo == "memoria":
                self.passo_memoria()
            elif self.modo == "pega":
                self.passo_pega(dt)
                if self.mj and self.mj["dir"] and agora - self.mj.get("dir_em", agora) > 0.25:
                    self.mj["dir"] = 0
            elif self.modo == "principal" and agora > proxima_fala:
                proxima_fala = agora + random.randint(25, 60)
                f = self.frase_humor()
                self.diz(f, 4)
                if any(p in f for p in ("fraca", "óleo", "bug", "entediado", "bem")):
                    self.som.toca("triste")
            self.vida_robo(dt, agora)
            if agora - self.salvo_em > 30:
                salvar(self.e)
                self.salvo_em = agora
            self.desenha(agora - self.t0, dt, agora)
            relogio.tick(15 if self.modo == "pega" else FPS)


class Mascote(Jogo):
    """So o desenho do C-2, para o modo vitrine da tela do LSA (sem tela propria, som ou botoes).

    Usa o save so para ler acessorios, pintura e versao; mostra o robo sempre feliz e
    acordado, e nunca grava nada.
    """

    def __init__(self):
        self.f_peq = fonte(12)
        self.f_peq_n = fonte(12, True)
        self.f_med = fonte(16, True)
        self.cache, self.icones, self.blocos = {}, {}, {}
        e = carregar() or completa(estado_novo(time.time()))
        e.update(dormindo=False, desligado=False, bug=False, alegria=100.0, saude=100.0,
                 bateria=max(e["bateria"], 60.0), oleo=max(e["oleo"], 60.0))
        self.e = e
        self.anim = None
        self.mj = None
        self.rx = self.alvo_x = 240.0
        self.olhar = [0.0, 0.0]


def main():
    jogo = Jogo()
    try:
        jogo.roda()
    finally:
        salvar(jogo.e)
        pygame.quit()


if __name__ == "__main__":
    main()

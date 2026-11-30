# Gera PNGs de todas as telas do lsa.py no PC (sem janela). Uso: python3 teste.py <pasta>
import os, sys
out = sys.argv[1]
aqui = os.path.dirname(os.path.abspath(__file__))
os.environ.update(LSA_DESCANSO="150", SDL_VIDEODRIVER="dummy", LSA_ROMS=os.path.join(aqui, "rom-teste"), LSA_PASTA=aqui,
                  LSA_TELA_RAW=os.path.join(out, "tela.raw"), LSA_BOTOES="/nao/existe",
                  LSA_BOTOES_LOG=os.path.join(out, "botoes.log"))
sys.path.insert(0, aqui)
sys.path.insert(1, os.path.expanduser("~/c2-robo"))
os.environ["LSA_PAGINA"] = os.path.join(out, "pagina")
os.environ["LSA_COTACAO"] = os.path.join(out, "cotacao.json")
os.environ["LSA_NOTICIAS"] = os.path.join(out, "noticias.json")
os.environ["LSA_AVIOES"] = os.path.join(out, "avioes.json")
os.environ["LSA_AVIOES_PERTO"] = os.path.join(out, "avioes-perto.json")
os.environ["LSA_AVISO"] = os.path.join(out, "aviso.json")
os.environ["LSA_F1"] = os.path.join(out, "f1.json")
os.environ["LSA_ONIBUS"] = os.path.join(out, "onibus.json")
os.environ["LSA_CLIMA"] = os.path.join(out, "clima.json")
os.environ["LSA_FUTEBOL"] = os.path.join(out, "futebol.json")
os.environ["LSA_VELOCIDADE"] = os.path.join(out, "velocidade.json")
os.environ["C2_PASTA"] = os.path.join(out, "c2-estado")
import pygame, lsa, time

t = lsa.Tela("/dev/null")
def foto(nome, apertar=None):
    t.desenha(forcar=True)
    if apertar:
        t.aperta(apertar)
    pygame.image.save(t.sup, os.path.join(out, nome + ".png"))

t0 = time.time(); t.monta_tela(); print("monta inicio %.0f ms" % ((time.time() - t0) * 1000))
foto("1-inicio"); foto("1b-apertado", "gb")
t.aciona("sistema"); foto("2-sistema")
t.aciona("desligar"); foto("3-confirma")
t.aciona("nao"); t.aciona("voltar")
t.aciona("sobre"); foto("6-sobre"); t.aciona("voltar")
t.aciona("gb"); foto("4-roms")
t.aciona("prox"); foto("5-roms-p2"); t.aciona("voltar"); assert t.modo == "inicio", t.modo
t.aciona("jogos"); foto("14-jogos"); t.aciona("voltar")
t.aciona("morse"); t.morse_txt = "LSA PUCRS"; t.morse_pos = 2; foto("17-morse")
t.aciona("tecla:X"); assert t.morse_txt == "LSA PUCRSX"; t.aciona("apaga"); t.aciona("voltar"); assert t.modo == "inicio", t.modo

t.aciona("relogio"); foto("16-relogio"); assert t.tecla_navegacao("ok") == "voltar"; t.aciona("voltar"); assert t.modo == "inicio", t.modo
t.aciona("futebol"); foto("18-futebol")
lsa.FUTEBOL_ARQ = os.path.join(out, "futebol-aovivo.json"); t.chave_base = None; foto("19-futebol-aovivo")
lsa.FUTEBOL_ARQ = os.path.join(out, "futebol.json"); t.aciona("voltar")
t.aciona("cotacao"); foto("22-cotacao"); t.aciona("moeda:BTC"); foto("23-cotacao-btc")
t.foco = 1; foto("24-cotacao-foco"); t.foco = None; t.aciona("voltar"); assert t.modo == "inicio"
t.inicio_pag = 1; foto("1e-pagina2-4apps"); assert [b.chave for b in t.botoes()][-1] == "onibus"; t.inicio_pag = 0
t.aciona("noticias"); foto("25-noticias"); t.aciona("prox"); foto("26-noticias-p2")
t.aciona("not:4"); assert t.modo == "noticia"; foto("27-noticia"); t.aciona("nprox"); assert t.not_sel == 5
t.aciona("voltar"); assert t.modo == "noticias" and t.pagina == 1; t.aciona("voltar"); assert t.modo == "inicio"
t.aciona("avioes"); foto("28-avioes"); t.aciona("av:perto"); foto("29-avioes-perto")
t.aciona("av:mundo"); assert t.av_vista == "mundo"; t.aciona("voltar"); assert t.modo == "inicio"
t.aciona("noticias"); t.aciona("assunto:2"); foto("30-noticias-esportes"); assert t.not_assunto == 2
t.aciona("not:1"); foto("31-noticia-esportes"); t.aciona("voltar"); t.aciona("voltar"); t.not_assunto = 0
# aviso de gol por cima da tela (Futebol aberto)
import json as _json
t.aciona("futebol")
_json.dump({"t": time.time(), "titulo": "GOL DO GRÊMIO!", "texto": "Corinthians 1 x 2 Grêmio  ·  80'",
            "cor": [0, 140, 220], "escudo": os.path.join(out, "escudos", "6273.png")}, open(os.environ["LSA_AVISO"], "w"))
t.aviso_mt = None; t.checa_aviso(); assert t.aviso
t.aviso = (t.aviso[0], time.time() - 1.0); t.desenha(); pygame.image.save(t.sup, os.path.join(out, "32-aviso-gol.png"))
t.aviso = (t.aviso[0], time.time() - 0.15); t.desenha(); pygame.image.save(t.sup, os.path.join(out, "33-aviso-entrando.png"))
t.aviso = (t.aviso[0], time.time() - 9); t.desenha(); assert t.aviso is None
t.aciona("voltar")
t.aciona("f1"); foto("34-f1"); t.aciona("f1tab"); foto("35-f1-pilotos"); t.aciona("f1:equipes"); foto("36-f1-equipes")
t.aciona("voltar"); assert t.modo == "f1"; t.aciona("voltar"); assert t.modo == "inicio"
t.inicio_pag = 0; foto("1f-pagina1-f1"); t.inicio_pag = 0
t.aciona("onibus"); foto("37-onibus"); t.aciona("voltar"); assert t.modo == "inicio"
t.aciona("sistema"); foto("20-sistema"); t.aciona("internet"); foto("21-internet"); t.aciona("voltar"); assert t.modo == "sistema"
t.aciona("voltar")
# duas paginas: 0 = Relogio/Sistema/Sobre, 1 = Jogos/C-2/Futebol
t.inicio_pag = 0; foto("1c-pagina1")
t.aciona("pagina:1"); assert t.inicio_pag == 1; foto("1d-pagina2")
assert [b.chave for b in t.botoes()] == ["futebol", "f1", "cotacao", "noticias", "avioes", "onibus"]
t.aciona("pagina:2"); assert t.inicio_pag == 2; foto("1g-pagina3-jogos")
assert [b.chave for b in t.botoes()] == ["c2", "doom", "gb", "morse"]; t.inicio_pag = 1
assert t.tecla_navegacao("voltar") == "pagina:0"; t.aciona("pagina:0"); assert t.inicio_pag == 0
# teclas: (1a so mostra o foco) dir, dir -> Sobre; dir de novo passa para a pagina 2 (Jogos)
t.foco = None
t.tecla_navegacao("dir"); t.tecla_navegacao("dir"); t.tecla_navegacao("dir")
assert t.foco == 2, t.foco
foto("7-foco")
t.tecla_navegacao("dir"); assert (t.inicio_pag, t.foco) == (1, 0), (t.inicio_pag, t.foco)
t.tecla_navegacao("esq"); assert (t.inicio_pag, t.foco) == (0, 2), (t.inicio_pag, t.foco)
assert t.tecla_navegacao("ok") == "sobre"
t.aciona("sobre"); assert t.modo == "sobre"
assert t.tecla_navegacao("voltar") == "voltar"; t.aciona("voltar"); assert t.modo == "inicio"

# saida para jogo: grava acao e a tela "Abrindo..." em RGB565
try:
    t.sai("gb:" + os.path.join(aqui, "rom-teste", "pokemon-crystal.gbc"))
except SystemExit:
    pass
raw = open(os.environ["LSA_TELA_RAW"], "rb").read()
assert len(raw) == 480 * 272 * 2, len(raw)
s = pygame.Surface((480, 272))
for y in range(272):
    for x in range(480):
        o = y * 960 + x * 2; v = raw[o] | raw[o + 1] << 8
        s.set_at((x, y), ((v >> 11) << 3, ((v >> 5) & 63) << 2, (v & 31) << 3))
pygame.image.save(s, os.path.join(out, "8-carregando-raw.png"))

# galeria
t.modo = "sobre"; foto("10-sobre-novo")
t.aciona("galeria"); foto("11-galeria")
t.aciona("prox"); t.aciona("prox"); t.aciona("prox"); foto("12-galeria-4")
assert t.tecla_navegacao("esq") == "ant"
t.aciona("voltar"); assert t.modo == "sobre", t.modo
t.aciona("voltar"); assert t.modo == "inicio"

# vitrine (um quadro, com fala)
import time as _t
lsa.VITRINE_FRASES = ["Sou o mascote do LSA!"]
pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))
orig_time = _t.time
t.roda_descanso()
pygame.image.save(t.sup, os.path.join(out, "13-vitrine.png"))

# protecao de tela (um quadro)
pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))
t.roda_descanso()
pygame.image.save(t.sup, os.path.join(out, "9-descanso.png"))
lsa.ABERTURA_SEG = 0.3
t.abertura(); pygame.image.save(t.sup, os.path.join(out, "0-abertura.png"))
print("tudo ok")

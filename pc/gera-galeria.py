# Recorta as fotos do site do LSA (fotos-site/) para a galeria da tela: 480x272 (tela cheia).
import os, pygame
aqui = os.path.dirname(os.path.abspath(__file__))
W, H = 480, 272
# (arquivo original, nome de saida, foco vertical 0=topo 1=baixo)
FOTOS = [("uav_front_hexa2.png", "1-drones.png", 0.45),
         ("usv_front-boats2.png", "2-barcos.png", 0.45),
         ("ugv_front-ugv2.png", "3-terrestres.png", 0.55),
         ("humanoides_infra-humanoides.png", "4-humanoides.png", 0.0),
         ("infra-equips.jpeg", "5-laboratorio.png", 0.4)]
pygame.init()
for orig, nome, foco in FOTOS:
    im = pygame.image.load(os.path.join(aqui, "fotos-site", orig))
    if im.get_bitsize() == 32:
        fundo = pygame.Surface(im.get_size()); fundo.fill((0, 0, 0)); fundo.blit(im, (0, 0)); im = fundo
    w, h = im.get_size()
    k = max(W / w, H / h)
    im = pygame.transform.smoothscale(im, (int(w * k + 0.999), int(h * k + 0.999)))
    x = (im.get_width() - W) // 2
    y = int((im.get_height() - H) * foco)
    out = pygame.Surface((W, H)); out.blit(im, (0, 0), (x, y, W, H))
    pygame.image.save(out, os.path.join(aqui, "galeria", nome))
    print(nome, im.get_size())

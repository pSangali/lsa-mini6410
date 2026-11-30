# Gera as imagens da tela do LSA a partir dos logos originais (rodar no PC).
import pygame
pygame.init()
src = pygame.image.load("pucrs-logo-original.png")
w, h = src.get_size()
xs, ys = [], []
for y in range(0, h, 2):
    for x in range(0, w, 2):
        c = src.get_at((x, y))
        if c.a > 40 and min(c.r, c.g, c.b) < 200:
            xs.append(x); ys.append(y)
x0, x1, y0, y1 = min(xs) - 4, max(xs) + 4, min(ys) - 4, max(ys) + 4
corte = pygame.Surface((x1 - x0, y1 - y0)); corte.fill((255, 255, 255))
corte.blit(src, (0, 0), (x0, y0, x1 - x0, y1 - y0))
for alt, nome in ((22, "pucrs-logo.png"), (13, "pucrs-logo-peq.png")):
    lw = round(corte.get_width() * alt / corte.get_height())
    pygame.image.save(pygame.transform.smoothscale(corte, (lw, alt)), nome)
    print(nome, lw, alt)
# amostra das cores oficiais
print(src.get_at((200, 600)), src.get_at((1000, 600)))

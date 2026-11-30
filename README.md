# LSA Mini6410

Sistema de tela de toque para a **FriendlyARM Mini6410** (tela de 4,3", 480x272) feito para a mesa do
**LSA – Laboratório de Sistemas Autônomos (PUCRS)**. Debian 8 + Python 2 + pygame, rodando direto no
framebuffer, sem X.

![Telas](docs/capa.png)

## O que tem

| Página | Apps |
|---|---|
| 1 | **Relógio** (com clima de Porto Alegre), **Sistema**, **Sobre o LSA** (com galeria de fotos) |
| 2 | **Futebol** (Grêmio e Inter: próximo jogo, placar ao vivo), **F1** (contagem, pódio, classificação e o traçado da pista), **Cotação** (dólar, euro, bitcoin com gráfico de 30 dias), **Notícias** (g1/ge: Geral, RS, Esportes, Tecnologia), **Aviões** (mapa do mundo e voos perto do LSA), **Ônibus** (próximos ônibus no Paradão da PUC, T1 e T13 em destaque) |
| 3 | **C-2** (robô-bichinho virtual), **Doom** (shareware), **Game Boy** (mednafen), **Código Morse** |

**Avisos por cima de qualquer tela:** gol, início e fim de jogo do Grêmio/Inter e largada/resultado da F1
aparecem numa faixa no topo, com som no buzzer e os LEDs piscando — até no meio do Doom ou do Game Boy.

## Copiar para a sua Mini6410

**Baixe o pacote em [Releases](../../releases/latest)**: `lsa-mini6410.img.xz`, `superboot-20111114.bin`,
`gravar-cartao.sh` e `LEIA-ME.txt`.

Precisa de um cartão SD/micro SD de **4 a 64 GB** (será apagado) e da placa ligada na internet por **cabo de rede**.

**Linux**

```sh
lsblk                                  # descubra o nome do cartão pelo TAMANHO (ex: /dev/sdb)
sudo ./gravar-cartao.sh /dev/sdX       # pede para digitar APAGAR; leva uns 5 min
```

**Windows**: grave `lsa-mini6410.img.xz` com o [balenaEtcher](https://etcher.balena.io/) e depois use o
SD-Flasher da FriendlyARM para gravar o `superboot-20111114.bin` (**sem** clicar em ReLayout).

**Ligar**: placa desligada → chave de boot **S2 em SD** → cartão → liga. O primeiro boot demora uns 2 minutos
a mais. Senha do root: `mini6410` (troque com `passwd`). As ROMs de Game Boy não vêm junto: copie as suas
para `/root/roms`.

> A memória interna (NAND) da placa **não é alterada**: voltando a chave para NAND, ela liga com o sistema
> que já tinha.

### Por que não é só um `.img`?

O chip S3C6410 procura o carregador (Superboot) **no fim do cartão**, numa posição que depende do tamanho
de cada cartão (1042 setores antes do fim, em cartões SDHC). O `gravar-cartao.sh` grava a imagem, aumenta a
partição do Debian para o cartão inteiro e põe o Superboot no lugar certo. O Superboot carrega o kernel da
partição FAT (`images/FriendlyARM.ini`, `Action=Run`) com `root=/dev/mmcblk0p2 init=/sbin/init-sd`.

## Estrutura

```
placa/     arquivos da placa, nos caminhos de verdade (/usr/local/bin, /usr/local/sbin, /etc/rc.local...)
  usr/local/bin/lsa.py        a tela (todos os apps)
  usr/local/bin/aviso.py      avisos por cima de qualquer tela
  usr/local/sbin/lsa-*        serviços que buscam os dados e gravam /var/cache/lsa/*.json
  usr/local/sbin/toque        tradutor + calibrador do touchscreen 1-wire
pc/        ferramentas do PC: teste.py (gera PNG de todas as telas), geradores dos mapas e dos ônibus
  fotos-site/                 fotos dos projetos do site do LSA (gera-galeria.py recorta para a galeria)
cartao/    como a imagem é montada (limpa.py, monta-imagem.sh, init-sd, FriendlyARM.ini) e o gravar-cartao.sh
docs/      capturas de tela
```

## Fontes dos dados (todas grátis, sem chave)

ESPN (futebol) · [Jolpica](https://github.com/jolpica/jolpica-f1) (F1) ·
[bacinger/f1-circuits](https://github.com/bacinger/f1-circuits) (traçados, MIT) · AwesomeAPI (cotação) ·
RSS do g1/ge · OpenSky Network e adsb.lol (aviões) · Open-Meteo (clima) ·
dadosabertos.poa.br (GTFS e tabela horária da EPTC) · Natural Earth (mapas, domínio público).

Logos do LSA e da PUCRS pertencem às respectivas instituições. Doom shareware © id Software (livre
redistribuição da versão shareware). Superboot © FriendlyARM.

> **Status:** sistema rodando todo dia na placa original. A gravação por cartão (chave em SD) foi conferida
> em simulação, mas ainda está sendo testada em placa.

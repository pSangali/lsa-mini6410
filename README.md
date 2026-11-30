<p align="center">
  <img src="docs/logo.png" alt="LSA" height="46">
</p>

<h1 align="center">LSA Mini6410</h1>

<p align="center">
  Tela de toque para a <b>FriendlyARM Mini6410</b> feita para a mesa do<br>
  <b>LSA – Laboratório de Sistemas Autônomos (PUCRS)</b>.<br>
  Futebol, F1, cotação, notícias, aviões, ônibus da PUC, jogos e avisos ao vivo,<br>
  pelo cabo de rede ou por Wi-Fi.
</p>

<p align="center">
  <a href="../../releases/latest"><img alt="Baixar" src="https://img.shields.io/badge/⬇_Baixar-pacote_do_cartão_SD-0a4b85?style=for-the-badge"></a>
  <img alt="Placa" src="https://img.shields.io/badge/placa-Mini6410_4,3%22-00aae1?style=for-the-badge">
</p>

<p align="center">
  <img src="docs/capa.png" alt="Telas do sistema" width="100%">
</p>

---

## ✨ O que tem

- 🕐 **Relógio** em tela cheia, com o clima de Porto Alegre
- ⚽ **Futebol**: próximo jogo do Grêmio e do Inter e placar ao vivo
- 🏎️ **F1**: contagem para a largada, pódio, classificação e o desenho da pista
- 💵 **Cotação**: dólar, euro e bitcoin, com gráfico de 30 dias
- 📰 **Notícias** do g1/ge: Geral, RS, Esportes e Tecnologia
- ✈️ **Aviões**: mapa do mundo e voos perto do LSA em tempo real
- 🚌 **Ônibus**: próximos ônibus no Paradão da PUC, com T1 e T13 em destaque
- 🤖 **C-2**: robozinho virtual para cuidar · 👾 **Doom** · 🎮 **Game Boy** · 📡 **Código Morse**
- 📶 **Wi-Fi**: escolha a rede e digite a senha na própria tela (com um adaptador USB RTL8191SU)
- 🔔 **Avisos por cima de qualquer tela**: gol, início e fim de jogo e largada e resultado da F1 aparecem numa faixa no topo, com som no buzzer e LEDs piscando, até no meio do Doom

## 📸 Telas

| | |
|:---:|:---:|
| <img src="docs/1c-pagina1.png" width="400"><br>Página 1: Relógio, Sistema e Sobre | <img src="docs/1d-pagina2.png" width="400"><br>Página 2: os apps ao vivo (deslize para trocar) |
| <img src="docs/1e-pagina3.png" width="400"><br>Página 3: jogos | <img src="docs/16-relogio.png" width="400"><br>Relógio com clima |
| <img src="docs/18-futebol.png" width="400"><br>Futebol | <img src="docs/32-aviso-gol.png" width="400"><br>Aviso de gol por cima da tela |
| <img src="docs/34-f1.png" width="400"><br>F1: próxima corrida e o desenho da pista | <img src="docs/35-f1-pilotos.png" width="400"><br>F1: classificação |
| <img src="docs/37-onibus.png" width="400"><br>Ônibus no Paradão da PUC | <img src="docs/22-cotacao.png" width="400"><br>Cotação |
| <img src="docs/28-avioes.png" width="400"><br>Aviões no mundo todo | <img src="docs/29-avioes-perto.png" width="400"><br>Voos perto do LSA |
| <img src="docs/25-noticias.png" width="400"><br>Notícias por assunto | <img src="docs/40-wifi.png" width="400"><br>Wi-Fi: redes ao alcance |
| <img src="docs/41-wifi-senha.png" width="400"><br>Wi-Fi: senha no teclado da tela | |

## 🚀 Instalar na sua Mini6410

<p align="center"><img src="docs/passos.png" alt="Baixe, grave o cartão, chave S2 em SD, ligue" width="100%"></p>

**Você precisa de:**
- uma Mini6410 com a tela de 4,3" (480x272);
- um cartão SD ou micro SD de **4 a 64 GB**. **Tudo nele será apagado**;
- internet para os apps ao vivo: **cabo de rede** ou um **adaptador Wi-Fi USB** compatível (veja [Wi-Fi](#-wi-fi));
- fonte de **5 V e 2 A** (com Wi-Fi, a placa pode puxar mais de 1,5 A).

### 1. Baixe

Em **[Releases](../../releases/latest)**, baixe os 4 arquivos para a mesma pasta:

| Arquivo | O que é |
|---|---|
| `lsa-mini6410.img.xz` | o sistema completo (100 MB) |
| `superboot-20111114.bin` | o carregador da FriendlyARM |
| `gravar-cartao.sh` | grava tudo no cartão (Linux) |
| `LEIA-ME.txt` | estas instruções, para levar junto |

Para conferir se o download veio inteiro (Linux): `sha256sum -c SHA256SUMS` (o arquivo também está na release).

### 2. Grave o cartão

<details open>
<summary><b>🐧 Linux (mais fácil)</b></summary>

```sh
lsblk                                  # ache o cartão pelo TAMANHO (ex: /dev/sdb ou /dev/mmcblk0)
sudo ./gravar-cartao.sh /dev/sdX       # troque sdX pelo seu cartão
```

O script mostra o cartão e pede para você digitar `APAGAR`. Em uns 5 minutos ele:
1. grava o sistema;
2. aumenta a partição para usar o cartão inteiro;
3. grava o carregador no lugar certo.

Por segurança, ele recusa discos que não são removíveis e discos com mais de 64 GB.
</details>

<details>
<summary><b>🪟 Windows</b></summary>

1. Abra o **[balenaEtcher](https://etcher.balena.io/)** → *Flash from file* → `lsa-mini6410.img.xz` → escolha o cartão → **Flash**.
2. Abra o **SD-Flasher** da FriendlyARM (vem nos arquivos/DVD da Mini6410):
   - *Image file to fuse*: `superboot-20111114.bin`
   - escolha o cartão
   - **não** clique em *ReLayout*, porque isso apagaria o sistema
   - clique em **Fuse**

No Windows o Debian fica com 1,9 GB, o que é mais que suficiente.
</details>

### 3. Chave S2 em SD

Com a placa **desligada**, mude a chave de boot **S2** (ao lado do slot do cartão) de **NAND** para **SD**.

> 💡 A memória interna (NAND) da placa **não é alterada**. Para voltar ao sistema que a placa já tinha,
> basta pôr a chave de volta em NAND.

### 4. Ligue

Coloque o cartão e ligue. O primeiro boot demora uns 2 minutos a mais, porque gera as chaves do SSH. Depois
aparece a abertura do LSA e o menu.

| | |
|---|---|
| **SSH** | `ssh root@IP-DA-PLACA`. O IP aparece no topo da tela |
| **Senha do root** | `mini6410`. Troque com `passwd` |
| **Game Boy** | as ROMs não vêm junto: `scp jogo.gbc root@IP-DA-PLACA:/root/roms/` |

## 📶 Wi-Fi

A Mini6410 não tem Wi-Fi, mas aceita um adaptador USB com o chip **Realtek RTL8191SU**
(aparece no `lsusb` como `0bda:8172`). O driver (`r8712u`) já vem no cartão e carrega sozinho.

1. Ligue o adaptador no **USB de cima** da placa (o mini-USB do lado da rede não serve).
2. Na tela: **Sistema → Internet → Wi-Fi ›**.
3. Toque na rede. Se tiver senha, digite no teclado da tela (**↑** maiúsculas, **123** números e
   símbolos, **Ver** mostra o que foi digitado) e toque em **Conectar**.

A rede fica salva e volta sozinha nos próximos boots. Se cair, a placa reconecta. Se a senha estiver
errada, a tela avisa em uns 30 segundos e volta para a rede de antes. O cabo continua funcionando junto.

- A senha é gravada só como hash (PSK), em `/etc/wpa_supplicant/wpa_supplicant.conf`.
- Redes que pedem **usuário e senha** (eduroam, redes de empresa) e redes ocultas não são suportadas.
- Outros chips (RTL8188CUS, RTL8188EU, MT7601…) **não funcionam** com este kernel. O adaptador só pega 2,4 GHz.

<details>
<summary><b>Como o driver foi feito</b></summary>

O kernel da placa (2.6.36 da FriendlyARM, de 2011) aceita módulos, mas não tem nenhum driver de Wi-Fi
nem `cfg80211`, só as *Wireless Extensions*. O `r8712u` só entrou no kernel 2.6.37 (em `staging/`, com o
firmware embutido e usando Wireless Extensions). Por isso o código dele foi compilado para o 2.6.36
(Bootlin gcc 5.4, `-std=gnu89`). Antes de carregar, conferimos contra o kernel da placa o tamanho e a
posição dos campos das estruturas que o driver usa (`sk_buff`, `net_device`, `urb`, `usb_device`,
`timer_list`, `struct module`). Detalhes em [`pc/wifi/COMO-COMPILAR.md`](pc/wifi/COMO-COMPILAR.md).
</details>

## 🛠️ Deu problema?

| Sintoma | O que fazer |
|---|---|
| Tela preta, nada acontece | Confira se a chave S2 está em **SD** e se a gravação terminou sem erro. No Windows, confira se o SD-Flasher fez o *Fuse* |
| Liga o sistema antigo | A chave ainda está em NAND |
| Apps sem dados ("sem internet?") | Ligue o cabo de rede ou conecte no Wi-Fi. A placa pega IP por DHCP e acerta a hora pela internet |
| "Adaptador Wi-Fi não encontrado" | Confira se o adaptador está no USB de cima e se é um RTL8191SU (`lsusb` mostra `0bda:8172`) |
| Wi-Fi cai, adaptador some ou a placa reinicia sozinha | Fonte fraca: use 5 V e 2 A ou mais, com cabo curto |
| Toque desalinhado | A calibração vem de uma placa igual e costuma servir. Se não servir, abra uma [issue](../../issues): tem um calibrador (`/usr/local/sbin/toque calibrar`), mas é preciso parar o serviço do toque antes |
| Quero ver onde parou | Serial a 115200 (carregador) e depois 38400 (Linux), com usuário root |

## ⚙️ Como funciona

```
 serviços (rc.local)                          tela (tty1)
 ┌───────────────┐   /var/cache/lsa/*.json   ┌──────────────┐
 │ lsa-futebol   │ ────────────────────────▶ │   lsa.py     │  pygame no framebuffer 480x272
 │ lsa-f1        │                           │  (todos os   │  redesenha só o que mudou
 │ lsa-cotacao   │                           │    apps)     │
 │ lsa-noticias  │     aviso.py              └──────────────┘
 │ lsa-avioes    │ ──── gol! largada! ─────▶  faixa no topo + buzzer + LEDs
 │ lsa-onibus …  │                            (por cima até dos jogos)
 └───────────────┘
```

- **Debian 8 armel**, Python 2.7 e pygame 1.9.1, direto no framebuffer, sem X. Kernel 2.6.36 da FriendlyARM.
- Cada app tem um **serviço** que busca os dados na internet e grava um JSON. A tela só lê esse arquivo.
- **Avisos**: com a tela aberta, ela desliza a faixa. Com um jogo aberto, o `aviso.py` pausa o jogo, desenha
  direto no framebuffer, toca o som e devolve a tela como estava.

<details>
<summary><b>Por que não é só um <code>.img</code>?</b></summary>

O chip S3C6410 procura o carregador (Superboot) **no fim do cartão**, 1042 setores antes do último em
cartões SDHC. Essa posição muda com o tamanho de cada cartão, e é isso que o `gravar-cartao.sh` resolve. O
Superboot lê `images/FriendlyARM.ini` na partição FAT (`Action=Run`) e liga o kernel com
`root=/dev/mmcblk0p2 init=/sbin/init-sd`.
</details>

## 📁 Estrutura do repositório

```
placa/     arquivos da placa, nos caminhos de verdade
  usr/local/bin/lsa.py        a tela (todos os apps)
  usr/local/bin/aviso.py      avisos por cima de qualquer tela
  usr/local/sbin/lsa-*        serviços que buscam os dados
  usr/local/bin/lsa_wifi.py   busca e conexão do Wi-Fi (usado pela tela)
  usr/local/sbin/wifi-sobe    carrega o driver e o wpa_supplicant no boot
  usr/local/sbin/netwatch     reconecta cabo/Wi-Fi e avisa os serviços quando a internet volta
  usr/local/sbin/toque        tradutor e calibrador do touchscreen 1-wire
  lib/modules/…/r8712u.ko     driver do adaptador Wi-Fi USB RTL8191SU
pc/        ferramentas do PC: teste.py (gera PNG de todas as telas), geradores dos mapas e dos ônibus
  wifi/                       como o driver do Wi-Fi foi compilado e conferido
  fotos-site/                 fotos dos projetos do site do LSA (gera-galeria.py recorta para a galeria)
cartao/    como a imagem é montada (limpa.py, monta-imagem.sh, init-sd, FriendlyARM.ini) e o gravar-cartao.sh
docs/      imagens deste README
```

## 🙏 Fontes dos dados (todas grátis, sem chave)

ESPN (futebol) · [Jolpica](https://github.com/jolpica/jolpica-f1) (F1) ·
[bacinger/f1-circuits](https://github.com/bacinger/f1-circuits) (traçados, MIT) · AwesomeAPI (cotação) ·
RSS do g1/ge · OpenSky Network e adsb.lol (aviões) · Open-Meteo (clima) ·
dadosabertos.poa.br (GTFS e tabela horária da EPTC) · Natural Earth (mapas, domínio público).

<sub>Os logos do LSA e da PUCRS pertencem às respectivas instituições. Doom shareware © id Software (a versão
shareware tem redistribuição livre). Superboot © FriendlyARM.</sub>

> **Status:** o sistema roda todo dia na placa original, agora pelo Wi-Fi. A instalação por cartão
> (chave em SD) foi conferida em simulação e ainda está sendo testada em placa.

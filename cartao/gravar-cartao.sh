#!/bin/bash
# Grava o sistema LSA da Mini6410 num cartao SD/micro SD (Linux, precisa de sudo).
#
#   sudo ./gravar-cartao.sh /dev/sdX
#
# O que faz:
#   1. grava lsa-mini6410.img.xz no cartao (particao FAT com o kernel + Debian em ext3);
#   2. aumenta a particao do Debian para usar o cartao inteiro;
#   3. grava o carregador Superboot no fim do cartao, onde o chip da Mini6410 procura
#      (a posicao depende do tamanho do cartao: por isso nao da para ser so um .img).
# Depois: chave de boot da placa em SD, cartao na placa, ligar.
set -euo pipefail
cd "$(dirname "$0")"
IMG=lsa-mini6410.img.xz
SB=superboot-20111114.bin
SB_SHA=ca0fc72eb66ddbf78c61d3386cb7ba74ca454173ce2cbb291674123ec96a46d0

erro() { echo "ERRO: $*" >&2; exit 1; }
[ $# -eq 1 ] || { echo "uso: sudo $0 /dev/sdX   (veja o nome do cartao com: lsblk)"; exit 1; }
[ "$(id -u)" -eq 0 ] || erro "rode com sudo"
DEV=$1
NOME=$(basename "$DEV")
[ -b "$DEV" ] || erro "$DEV nao existe"
[ -e "/sys/block/$NOME" ] || erro "use o disco inteiro (ex: /dev/sdb ou /dev/mmcblk0), nao uma particao"
for f in "$IMG" "$SB"; do [ -f "$f" ] || erro "falta o arquivo $f nesta pasta"; done
echo "$SB_SHA  $SB" | sha256sum -c --quiet - || erro "$SB corrompido"

SETORES=$(cat "/sys/block/$NOME/size")
GB=$((SETORES / 2097152))
[ "$SETORES" -ge 7000000 ] || erro "cartao pequeno demais: precisa de 4 GB ou mais"
[ "$SETORES" -le 134217728 ] || erro "$DEV tem mais de 64 GB: nao parece um cartao SD (seguranca)"
case "$NOME" in nvme*|loop*|zram*|dm-*|md*) erro "$DEV nao e um cartao SD";; esac
if [ "$(cat "/sys/block/$NOME/removable")" != 1 ] && [[ "$NOME" != mmcblk* ]]; then
    erro "$DEV nao e removivel: nao parece um cartao SD (seguranca)"
fi
if lsblk -nro MOUNTPOINT "$DEV" | grep -qE '^/$|^/boot|^/home|^\[SWAP\]'; then
    erro "$DEV tem o sistema deste computador montado"
fi

echo
lsblk -o NAME,SIZE,MODEL,LABEL,MOUNTPOINT "$DEV"
echo
echo ">>> TUDO o que estiver em $DEV (~${GB} GB) sera APAGADO."
read -r -p ">>> Digite APAGAR para continuar: " R
[ "$R" = APAGAR ] || erro "cancelado"

for p in $(lsblk -nro NAME "$DEV" | tail -n +2); do umount "/dev/$p" 2>/dev/null || true; done

echo "1/3 gravando o sistema (alguns minutos)..."
xz -dc "$IMG" | dd of="$DEV" bs=4M conv=fsync status=progress
sync
partprobe "$DEV" 2>/dev/null || blockdev --rereadpt "$DEV" 2>/dev/null || true
sleep 2

echo "2/3 aumentando a particao do Debian para o cartao todo..."
P2=$(lsblk -nrpo NAME "$DEV" | sed -n 3p)
FIM=$((SETORES - 8192))                       # deixa os ultimos 4 MiB livres para o Superboot
INI=$(sfdisk -d "$DEV" | awk -F'[=,]' '/start=/{n++; if(n==2){gsub(/ /,"",$2); print $2}}')
echo "start=$INI, size=$((FIM - INI)), type=83" | sfdisk -q --no-reread -N 2 "$DEV"
partprobe "$DEV" 2>/dev/null || blockdev --rereadpt "$DEV" 2>/dev/null || true
sleep 2
e2fsck -fy "$P2" >/dev/null 2>&1 || true
resize2fs "$P2"

echo "3/3 gravando o Superboot no fim do cartao..."
# S3C6410 (cartao SDHC): BL1 de 8 KB fica 1042 setores antes do fim; o Superboot (256 KB + 8 KB)
# termina exatamente no fim do BL1.
SEEK=$((SETORES - 1042 - 512))
dd if="$SB" of="$DEV" bs=512 seek=$SEEK conv=fsync,notrunc status=none
sync
echo
echo "PRONTO. Tire o cartao, ponha na Mini6410, mude a chave de boot (S2) para SD e ligue."
echo "1o boot demora ~2 min a mais (gera as chaves do SSH). Senha do root: mini6410 (troque com passwd)."

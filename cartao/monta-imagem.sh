#!/bin/bash
# Monta lsa-mini6410.img (sem root): FAT32 com Superboot.ini + kernel, ext3 com o Debian da placa.
# uso: monta-imagem.sh rootfs-limpo.tar.gz
set -euo pipefail
export PATH="$(cd "$(dirname "$0")" && pwd)/mtools/x/usr/bin:$PATH"
export MTOOLS_SKIP_CHECK=1
K=$(cd "$(dirname "$0")" && pwd)
TAR=$(realpath "$1")
W=$K/trabalho
IMG=$K/lsa-mini6410.img
FAT_MB=64
EXT_MB=1900                       # cabe em qualquer cartao de 4 GB (sobra o fim para o Superboot)
rm -rf "$W"; mkdir -p "$W"

# 1) ext3 a partir do tar. Dentro de "unshare -r" o tar extrai tudo como se fosse root (dono 0);
#    donos diferentes de root e dispositivos sao acertados depois com o debugfs.
mkdir "$W/raiz"
unshare -r bash -c "tar --numeric-owner -xpzf '$TAR' -C '$W/raiz' 2>/dev/null || true
  mke2fs -q -F -t ext3 -L lsa-raiz -E root_owner=0:0 -d '$W/raiz' '$W/ext3.img' ${EXT_MB}M"
python3 - "$TAR" > "$W/donos.cmd" <<'EOF'
import sys, tarfile
for m in tarfile.open(sys.argv[1]):
    p = "/" + m.name.lstrip("./")
    if p == "/":
        continue
    if m.ischr() or m.isblk():
        d, b = p.rsplit("/", 1)
        print("cd %s" % (d or "/")); print("mknod %s %s %d %d" % (b, "c" if m.ischr() else "b", m.devmajor, m.devminor))
    if m.uid or m.gid:
        print("sif %s uid %d" % (p, m.uid)); print("sif %s gid %d" % (p, m.gid))
for p, maj, mi in (("/dev/console", 5, 1), ("/dev/null", 1, 3)):
    print("cd /dev"); print("mknod %s c %d %d" % (p[5:], maj, mi))
    print("sif %s mode 020600" % p if p == "/dev/console" else "sif %s mode 020666" % p)
EOF
debugfs -w -f "$W/donos.cmd" "$W/ext3.img" >"$W/debugfs.log" 2>&1
e2fsck -fy "$W/ext3.img" >/dev/null 2>&1 || true
e2fsck -fn "$W/ext3.img"

# 2) FAT32 com images/FriendlyARM.ini e images/Linux/zImage
mkfs.vfat -F 32 -n LSA-BOOT -C "$W/fat.img" $((FAT_MB * 1024)) >/dev/null
python3 - "$W/fat.img" "$K/fat" <<'EOF'
import sys, subprocess, os
img, base = sys.argv[1], sys.argv[2]
for raiz, dirs, arqs in os.walk(base):
    rel = os.path.relpath(raiz, base)
    if rel != ".":
        subprocess.check_call(["mmd", "-i", img, "::/" + rel])
    for a in arqs:
        subprocess.check_call(["mcopy", "-i", img, os.path.join(raiz, a), "::/" + (rel + "/" if rel != "." else "") + a])
EOF

# 3) cartao: MBR, p1 FAT32 (LBA) a partir de 1 MiB, p2 Linux logo depois
TOTAL_MB=$((1 + FAT_MB + EXT_MB))
truncate -s 0 "$IMG"; truncate -s ${TOTAL_MB}M "$IMG"
sfdisk -q "$IMG" <<EOF
label: dos
start=1MiB, size=${FAT_MB}MiB, type=c
start=$((1 + FAT_MB))MiB, size=${EXT_MB}MiB, type=83
EOF
dd if="$W/fat.img" of="$IMG" bs=1M seek=1 conv=notrunc status=none
dd if="$W/ext3.img" of="$IMG" bs=1M seek=$((1 + FAT_MB)) conv=notrunc status=none
sfdisk -l "$IMG"
rm -rf "$W"
echo "pronto: $IMG"

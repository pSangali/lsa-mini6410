#!/usr/bin/env python3
"""rootfs-bruto.tar.gz (copia da placa) -> rootfs-limpo.tar.gz (para dar a outra pessoa).

- senha do root vira SENHA (o hash da senha do dono nao vai junto);
- logs zerados (ficam os arquivos, vazios);
- tira dados pessoais que sobraram (listados em TIRA);
- poe /sbin/init-sd (boot pelo cartao com a chave em SD).
"""
import io
import os
import subprocess
import sys
import tarfile
import time

SENHA = "mini6410"
TIRA_PREFIXOS = ("root/.ssh", "root/.c2", "root/roms/saves/", "root/.bash_history", "root/.lesshst",
                 "root/.viminfo", "root/.python_history", "var/lib/dhcp/", "etc/ssh/ssh_host_",
                 "var/cache/lsa/f1-avisos", "var/cache/lsa/tmp", "root/.mednafen/sav", "root/.mednafen/mcs",
                 "etc/machine-id", "var/lib/dbus/machine-id", "root/.scummvm", "root/.config/pulse",
                 "root/lsa-", "etc/rc.local.bak", "root/jogos.bak")
ROM_EXT = (".gb", ".gbc", ".gba", ".nes", ".sms", ".gg", ".smd", ".bin")

src, dst, extra = sys.argv[1], sys.argv[2], sys.argv[3]
hash_ = subprocess.check_output(["openssl", "passwd", "-6", SENHA]).decode().strip()
tirados = []
with tarfile.open(src) as t, tarfile.open(dst, "w:gz", compresslevel=6, format=tarfile.GNU_FORMAT) as o:
    for m in t:
        n = m.name[2:] if m.name.startswith("./") else m.name
        if any(n.startswith(p) for p in TIRA_PREFIXOS) or (n.startswith("root/roms/") and n.lower().endswith(ROM_EXT)):
            tirados.append(n)
            continue
        if n.startswith(("usr/local/", "root/")) and (n.endswith(".bak") or ".bak-" in n or ".novo" in n) and not m.isdir():
            tirados.append(n)
            continue
        if m.isfile() and n == "etc/shadow":
            linhas = t.extractfile(m).read().decode().splitlines()
            linhas = [(":".join([l.split(":")[0], hash_] + l.split(":")[2:]) if l.startswith("root:") else l)
                      for l in linhas]
            dados = ("\n".join(linhas) + "\n").encode()
            m.size = len(dados)
            o.addfile(m, io.BytesIO(dados))
            continue
        if m.isfile() and n.startswith("var/log/"):
            m.size = 0
            o.addfile(m)
            continue
        o.addfile(m, t.extractfile(m) if m.isfile() else None)
    for raiz, _, arqs in os.walk(extra):
        for a in arqs:
            p = os.path.join(raiz, a)
            ti = o.gettarinfo(p, "./" + os.path.relpath(p, extra))
            ti.uid = ti.gid = 0
            ti.uname = ti.gname = "root"
            with open(p, "rb") as f:
                o.addfile(ti, f)
print("tirados:", len(tirados))
for x in tirados[:40]:
    print("  ", x)

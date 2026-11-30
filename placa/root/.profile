# ~/.profile: executed by Bourne-compatible login shells.

if [ "$BASH" ]; then
  if [ -f ~/.bashrc ]; then
    . ~/.bashrc
  fi
fi

mesg n

# Tela inicial do LSA na tela da placa (so no login automatico da tty1, nao no ssh).
# "Terminal" na tela volta para ca; digite lsa para abrir de novo.
if [ "$(tty)" = /dev/tty1 ] && [ -z "$LSA_ABERTA" ]; then
  export LSA_ABERTA=1
  lsa
fi

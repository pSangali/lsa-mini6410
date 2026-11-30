# Driver Wi-Fi (r8712u) para o kernel 2.6.36-FriendlyARM

O kernel da Mini6410 (`2.6.36-FriendlyARM #13 PREEMPT Wed Nov 16 2011`) aceita módulos e não usa
versionamento de símbolos (`CONFIG_MODVERSIONS` desligado). Então o módulo carrega se a *vermagic* bater
(`2.6.36-FriendlyARM preempt mod_unload ARMv6`). Mas ele só **funciona** se as estruturas do kernel tiverem
o mesmo tamanho e os mesmos campos. Por isso a configuração precisa ser igual à da placa, e não só a versão.

O código do 2.6.36 da FriendlyARM não está publicado. Montamos então uma configuração equivalente,
conferida contra o kernel que roda na placa.

## Resultado

- `config-2.6.36-mini6410`: `.config` do kernel 2.6.36 oficial (kernel.org) equivalente ao da placa.
- `placa/lib/modules/2.6.36-FriendlyARM/extra/r8712u.ko`: o driver, sem informação de depuração.

## Passo a passo

1. Compilador: Bootlin `armv6-eabihf--glibc--stable-2017.05` (gcc 5.4). O Linaro 4.9 saiu do ar.
2. Kernel `linux-2.6.36` do kernel.org, com três ajustes para compilar com ferramentas novas:
   - `cp include/linux/compiler-gcc4.h include/linux/compiler-gcc5.h`
   - em `kernel/timeconst.pl`, trocar `defined(@val)` por `@val` (Perl novo)
   - compilar com `KCFLAGS=-std=gnu89`
3. Configuração: partimos do `config_mini6410_n43` do kernel 2.6.38 da FriendlyARM e ajustamos até a lista
   de símbolos do `vmlinux` bater com o `/proc/kallsyms` da placa:
   - ligados: `PM`, `SUSPEND`, `TIMER_STATS`, `CPU_FREQ`, `TREE_RCU`, `MAGIC_SYSRQ`
   - desligados: `TREE_PREEMPT_RCU`, `OABI_COMPAT`, `DEBUG_SPINLOCK`, `DEBUG_PREEMPT`, `DEBUG_RT_MUTEXES`,
     `SCHED_DEBUG`, `DEBUG_MEMORY_INIT`
   - `MACH_SMDK6410` no lugar da Mini6410 (que só entrou no 2.6.37; não muda as estruturas)
   - `HOSTAP=m` só para ligar `WIRELESS_EXT`/`WEXT_*`, que a placa tem
   - `INITRAMFS_SOURCE` vazio
4. `make ARCH=arm CROSS_COMPILE=arm-linux- KCFLAGS=-std=gnu89 vmlinux`
5. Driver: pasta `drivers/staging/rtl8712` da tag `v2.6.37` do Linux (firmware embutido em `farray.h`):

   ```sh
   make -C linux-2.6.36 ARCH=arm CROSS_COMPILE=arm-linux- KCFLAGS=-std=gnu89 M=$PWD CONFIG_R8712U=m modules
   arm-linux-strip --strip-debug -o r8712u-s.ko r8712u.ko
   ```

## Como conferimos

- **Símbolos:** comparamos o `System.map` com o `/proc/kallsyms` da placa. Cada opção que liga ou
  desliga funções aparece ali.
- **Estruturas:** comparamos o código de máquina de funções exportadas do zImage da placa (descompactado) com
  o do nosso `vmlinux`, olhando os deslocamentos `[rX, #n]` que elas usam. Saíram iguais:
  `sk_buff` (160 bytes), `net_device` (832), `urb`, `usb_device`, `timer_list`, `struct module` (328) e os
  mutex/workqueue.
- **Diferença conhecida:** a `task_struct` da placa é maior (patches do Android). O r8712u não acessa
  essa estrutura direto.
- **Exports:** todos os símbolos que o módulo usa existem nos `__ksymtab_*` da placa.

## Tentativa que não deu certo

Um adaptador **RTL8188CUS** (`0bda:8176`) com o driver da Realtek `8192cu` v4.0.5 carregou e criou o `wlan0`,
mas não recebeu nenhum pacote. O mesmo adaptador também não achou rede nenhuma num PC com Linux atual, então
o defeito era do adaptador. O driver não foi incluído porque não deu para testar com um adaptador bom.

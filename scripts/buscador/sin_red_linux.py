"""Corta la red DE RAÍZ en Linux para un comando y TODOS sus hijos, con un filtro seccomp del kernel: sin root, sin paquetes, solo Python estándar.
Funciona donde unshare y bwrap no (Ubuntu 24.04 con AppArmor, contenedores Docker): basta un kernel con seccomp (todas las distribuciones actuales).

Qué rechaza el kernel (error «sin permiso», EACCES), igual que sandbox-exec «deny network*» en macOS:
- socket(): CUALQUIER socket, de cualquier familia (internet IPv4/IPv6, netlink, paquetes crudos, Unix…). Sin sockets no hay conexión posible, ni DNS.
- socketpair() salvo el par local AF_UNIX (dos extremos ya unidos entre sí; Python lo usa internamente y no llega a ninguna red).
- io_uring (puede crear sockets sin pasar por socket()), ptrace, process_vm_readv/writev y pidfd_getfd (tomar o manejar sockets de otro proceso).
- Cualquier llamada de otra arquitectura (p. ej. la interfaz de 32 bits desde un proceso de 64): así no hay atajos.
El filtro va con no_new_privs: no se puede quitar ni aflojar, sobrevive a exec y lo heredan todos los procesos hijos.

Uso:  python3 -I sin_red_linux.py -- comando [argumentos…]      (instala el filtro y reemplaza este proceso por el comando)
      python3 -I sin_red_linux.py --probar                       (instala el filtro en sí mismo y comprueba que todo quedó bloqueado)
Si no puede instalar el filtro, NO corre el comando (sale con 126): nunca corre sin aislar.
Network cut at the root on Linux: seccomp filter (no root, stdlib only); any socket is refused by the kernel for the command and all its children."""
import ctypes, os, platform, sys

EACCES = 13
# arquitectura → (AUDIT_ARCH, números de llamada al sistema). Fuente: tablas de syscalls del kernel (x86_64: syscall_64.tbl; aarch64: unistd genérico).
ARCHS = {
    "x86_64": (0xC000003E, dict(socket=41, socketpair=53, ptrace=101, process_vm_readv=310, process_vm_writev=311,
                                io_uring_setup=425, io_uring_enter=426, io_uring_register=427, pidfd_getfd=438)),
    "aarch64": (0xC00000B7, dict(socket=198, socketpair=199, ptrace=117, process_vm_readv=270, process_vm_writev=271,
                                 io_uring_setup=425, io_uring_enter=426, io_uring_register=427, pidfd_getfd=438)),
}
ARCHS["amd64"], ARCHS["arm64"] = ARCHS["x86_64"], ARCHS["aarch64"]
LD_W_ABS, JEQ, JGE, RET = 0x20, 0x15, 0x35, 0x06
PERMITIR, NEGAR = 0x7FFF0000, 0x00050000 | EACCES  # SECCOMP_RET_ALLOW, SECCOMP_RET_ERRNO(EACCES)
AF_UNIX = 1


class _Instr(ctypes.Structure):
    _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte), ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint)]


class _Prog(ctypes.Structure):
    _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.POINTER(_Instr))]


def programa(maquina=None):
    """Programa BPF del filtro para esta arquitectura (lista de (code, jt, jf, k)). ValueError si la arquitectura no está soportada."""
    maquina = (maquina or platform.machine()).lower()
    if maquina not in ARCHS: raise ValueError(f"arquitectura sin soporte: {maquina}")
    arch, nr = ARCHS[maquina]
    negadas = [nr[n] for n in ("socket", "ptrace", "process_vm_readv", "process_vm_writev", "io_uring_setup", "io_uring_enter", "io_uring_register", "pidfd_getfd")]
    p = [(LD_W_ABS, 0, 0, 4),            # A = seccomp_data.arch
         (JEQ, 1, 0, arch),               # ¿arquitectura propia? sigue; si no, niega
         (RET, 0, 0, NEGAR),
         (LD_W_ABS, 0, 0, 0)]             # A = seccomp_data.nr
    if arch == ARCHS["x86_64"][0]:
        p += [(JGE, 0, 1, 0x40000000), (RET, 0, 0, NEGAR)]  # interfaz x32 (bit 30): niega
    for n in negadas: p += [(JEQ, 0, 1, n), (RET, 0, 0, NEGAR)]  # ¿es una de las negadas? niega; si no, salta a la siguiente pregunta
    return p + [(JEQ, 0, 3, nr["socketpair"]),  # socketpair: solo el par local AF_UNIX; cualquier otra llamada salta al permiso final
                (LD_W_ABS, 0, 0, 16),            # A = args[0] (dominio), 32 bits bajos (little-endian en x86_64 y aarch64)
                (JEQ, 1, 0, AF_UNIX),
                (RET, 0, 0, NEGAR),
                (RET, 0, 0, PERMITIR)]


def instalar():
    """Instala el filtro en ESTE proceso (y en todo lo que lance después). Lanza OSError si el kernel no lo acepta."""
    if not sys.platform.startswith("linux"): raise OSError("solo Linux")
    ins = programa(); arr = (_Instr * len(ins))(*[_Instr(*i) for i in ins]); prog = _Prog(len(ins), arr)
    libc = ctypes.CDLL(None, use_errno=True); libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong]
    if libc.prctl(38, 1, None, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_NO_NEW_PRIVS) falló")
    if libc.prctl(22, 2, ctypes.cast(ctypes.byref(prog), ctypes.c_void_p), 0, 0) != 0:  # PR_SET_SECCOMP, SECCOMP_MODE_FILTER
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_SECCOMP) falló")


def probar():
    """Comprueba, ya dentro del filtro, que no se puede abrir ningún socket ni usar los atajos. Devuelve la lista de fallas (vacía = aislado)."""
    import errno, socket
    fallas = []
    for nombre, fam, tipo in (("ipv4-udp", socket.AF_INET, socket.SOCK_DGRAM), ("ipv4-tcp", socket.AF_INET, socket.SOCK_STREAM), ("ipv6", socket.AF_INET6, socket.SOCK_DGRAM),
                              ("unix", socket.AF_UNIX, socket.SOCK_STREAM), ("netlink", getattr(socket, "AF_NETLINK", 16), socket.SOCK_DGRAM), ("paquetes", getattr(socket, "AF_PACKET", 17), socket.SOCK_DGRAM)):
        try: socket.socket(fam, tipo).close(); fallas.append(nombre)
        except OSError as e:
            if e.errno not in (errno.EACCES, errno.EPERM): fallas.append(f"{nombre}:{errno.errorcode.get(e.errno)}")
    try: a, b = socket.socketpair(); a.close(); b.close()
    except OSError: fallas.append("socketpair-local-bloqueado")  # debe funcionar: lo usan Python y asyncio por dentro
    libc = ctypes.CDLL(None, use_errno=True); _, nr = ARCHS[platform.machine().lower()]
    for nombre in ("io_uring_setup", "ptrace", "pidfd_getfd"):
        if libc.syscall(nr[nombre], 0, 0, 0, 0) != -1 or ctypes.get_errno() not in (errno.EACCES, errno.EPERM): fallas.append(nombre)
    try:
        import urllib.request; urllib.request.urlopen("https://huggingface.co", timeout=3); fallas.append("urllib")
    except OSError: pass
    return fallas


def main():
    a = sys.argv[1:]
    try: instalar()
    except (OSError, ValueError, AttributeError) as e:
        print(f"[ALTO] no se pudo cortar la red con seccomp ({e}); no se corre nada.", file=sys.stderr); sys.exit(126)
    if a[:1] == ["--probar"]:
        f = probar(); print("sin-red" if not f else "FALLAS: " + ", ".join(f)); sys.exit(0 if not f else 1)
    if a[:1] == ["--"]: a = a[1:]
    if not a: print("Uso: python3 -I sin_red_linux.py -- comando [argumentos…]  |  --probar", file=sys.stderr); sys.exit(2)
    os.execvp(a[0], a)  # el filtro sigue vigente en el comando y en todos sus hijos


if __name__ == "__main__":
    main()

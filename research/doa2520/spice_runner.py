"""Run ngspice via binary or its shared library (no reduced circuit solver)."""
import ctypes as C
import ctypes.util
import shutil
import subprocess
import sys
from pathlib import Path

def main():
    deck = Path(sys.argv[1]).resolve()
    binary = shutil.which("ngspice")
    if binary:
        return subprocess.call([binary, "-b", str(deck)], cwd=deck.parent)
    lib = C.CDLL(ctypes.util.find_library("ngspice") or "libngspice.so.0")
    out_type = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
    exit_type = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
    errors = []
    @out_type
    def output(s, ident, user):
        print(s.decode(errors="replace"), flush=True)
        return 0
    @exit_type
    def exited(status, immediate, quit_, ident, user):
        if status: errors.append(status)
        return 0
    lib.ngSpice_Init.argtypes = [out_type, out_type, exit_type, C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p]
    lib.ngSpice_Command.argtypes=[C.c_char_p]
    lib.ngSpice_Init(output, output, exited, None, None, None, None)
    import os
    os.chdir(deck.parent)
    status = lib.ngSpice_Command(("source " + deck.name).encode())
    return status or (errors[0] if errors else 0)
if __name__ == "__main__":
    sys.exit(main())

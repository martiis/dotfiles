"""Atomic moves for Linux systems with older GNU mv."""
import ctypes
import os
import sys


def main():
    operation, *paths = sys.argv[1:]
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    if operation == "check":
        return
    if operation == "stage":
        os.replace(*paths)
        return

    # Linux renameat2 flags and AT_FDCWD from the system headers.
    flag = {"create": 1, "exchange": 2}[operation]
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                       ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    source, target = map(os.fsencode, paths)
    if rename(-100, source, -100, target, flag) != 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Computes autorun.check for an MPC Sample firmware-1.3.0.12 SD autorun package.

Documented formula (orrpunk-art/virtual-mpc-sample, docs/CUSTOM_FIRMWARE.md):
    autorun.check = lowercase hex SHA-256 of
                    bytes(autorun.json) + bytes(autorun.sh) + ASCII(SALT)

Usage: make_autorun_check.py AUTORUN_JSON AUTORUN_SH > autorun.check
"""
import hashlib
import sys

SALT = b"f7bed1c9-7e90-4731-9194-c996666b4331"


def compute(json_bytes, sh_bytes):
    h = hashlib.sha256()
    h.update(json_bytes)
    h.update(sh_bytes)
    h.update(SALT)
    return h.hexdigest()


def main():
    json_path, sh_path = sys.argv[1], sys.argv[2]
    with open(json_path, "rb") as f:
        json_bytes = f.read()
    with open(sh_path, "rb") as f:
        sh_bytes = f.read()
    print(compute(json_bytes, sh_bytes))


if __name__ == "__main__":
    main()

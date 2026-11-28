#!/usr/bin/env python3
"""
Stress test for make_autorun_check.py: computes autorun.check 400 times over
randomized autorun.json / autorun.sh content, using TWO independent code
paths each time --
  (a) make_autorun_check.compute() (Python hashlib, in-process)
  (b) a shell pipeline: cat json sh salt-file | sha256sum
-- and asserts they agree every time. Also checks determinism (same input
twice gives the same hash) and sensitivity (changing one byte changes the
hash). This verifies the IMPLEMENTATION is correct and stable; it cannot
verify the stock firmware accepts the result without a real device or the
real firmware image in the emulator.
"""
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_autorun_check as mac  # noqa: E402

N = 400


def shell_reference(json_bytes, sh_bytes, tmpdir):
    jp = os.path.join(tmpdir, "a.json")
    sp = os.path.join(tmpdir, "a.sh")
    saltp = os.path.join(tmpdir, "salt")
    with open(jp, "wb") as f:
        f.write(json_bytes)
    with open(sp, "wb") as f:
        f.write(sh_bytes)
    with open(saltp, "wb") as f:
        f.write(mac.SALT)
    out = subprocess.run(
        "cat '%s' '%s' '%s' | sha256sum" % (jp, sp, saltp),
        shell=True, capture_output=True, text=True, check=True,
    )
    return out.stdout.split()[0]


def random_bytes(rng, n):
    return bytes(rng.randrange(256) for _ in range(n))


def main():
    rng = random.Random(12345)
    passed = 0
    with tempfile.TemporaryDirectory() as tmpdir:
        for i in range(N):
            jlen = rng.randrange(0, 400)
            slen = rng.randrange(0, 2000)
            json_bytes = random_bytes(rng, jlen)
            sh_bytes = random_bytes(rng, slen)

            a = mac.compute(json_bytes, sh_bytes)
            b = shell_reference(json_bytes, sh_bytes, tmpdir)
            assert a == b, "case %d: python=%s shell=%s" % (i, a, b)

            # determinism: recomputing in-process gives the same answer
            a2 = mac.compute(json_bytes, sh_bytes)
            assert a == a2, "case %d: not deterministic" % i

            # sensitivity: flipping one byte (when there's at least one) changes the hash
            if jlen > 0:
                mutated = bytearray(json_bytes)
                mutated[0] ^= 0xFF
                c = mac.compute(bytes(mutated), sh_bytes)
                assert c != a, "case %d: insensitive to a changed byte" % i

            passed += 1
    print("PASS: %d/%d cases agreed (python hashlib == independent shell sha256sum), "
          "deterministic, and sensitive to changes" % (passed, N))


if __name__ == "__main__":
    main()

#!/bin/sh
# Runs tools/safe_test.py inside a throwaway Ubuntu Linux container, so the
# QEMU checks (qemu-arm / qemu-aarch64) work on a Mac too.
#
#   sh tools/safe_test_docker.sh            # from the mpc-sample-mod folder
#   sh tools/safe_test_docker.sh --verbose  # any safe_test.py options pass through
#
# Needs Docker Desktop running. First run downloads Ubuntu and the tools
# (a few minutes); the container is deleted afterwards. Only this folder is
# shared with it, so it can't see or change anything else on your computer.
set -eu
MOD="$(cd "$(dirname "$0")/.." && pwd)"
PACK="$(dirname "$MOD")"
exec docker run --rm --platform linux/amd64 \
  -v "$PACK":/pack -w /pack/mpc-sample-mod \
  ubuntu:24.04 sh -c '
    set -e
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq
    apt-get install -y -qq --no-install-recommends \
      python3 python3-pil git ca-certificates make gcc g++ dash busybox \
      qemu-user g++-aarch64-linux-gnu g++-arm-linux-gnueabihf >/dev/null
    exec python3 tools/safe_test.py --strict "$@"
  ' safe-test "$@"

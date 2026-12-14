# SHOCKER GOLD theme
#
#   make test     host tests (any Linux/macOS computer with a C compiler)
#   make device   build/libshocker_theme.so for the MPC Sample (AArch64)
#   make qemu-test  run the host tests as AArch64 binaries under qemu-aarch64
#   make all      all of the above
#
# Cross compiler: aarch64-linux-gnu-gcc (Debian/Ubuntu: gcc-aarch64-linux-gnu),
# or the emulator's Docker image, see README.md.

CC       ?= cc
CROSS    ?= aarch64-linux-gnu-
CFLAGS   := -std=c99 -O2 -Wall -Wextra -Werror
DEVFLAGS := -std=c99 -O2 -Wall -Wextra -Werror -fPIC -shared \
            -fno-stack-protector -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=0 \
            -Wl,--hash-style=both -Wl,-z,relro -Wl,-z,now

SRC = src/shocker_color.c src/shocker_theme.c

all: test device qemu-test preload-smoke

build:
	mkdir -p build

build/test_color: tests/test_color.c src/shocker_color.c | build
	$(CC) $(CFLAGS) -o $@ $^ -lm

build/test_hooks: tests/test_hooks.c $(SRC) | build
	$(CC) $(CFLAGS) -DSHOCKER_HOST_TEST -o $@ $^ -lpthread

test: build/test_color build/test_hooks
	./build/test_color
	./build/test_hooks
	sh tests/test_autorun.sh

build/libshocker_theme.so: $(SRC) src/*.h | build
	$(CROSS)gcc $(DEVFLAGS) -o $@ $(SRC) -ldl -lpthread
	@echo "glibc versions needed:"; $(CROSS)objdump -T $@ | grep -o 'GLIBC_[0-9.]*' | sort -uV
	@if $(CROSS)objdump -T $@ | grep -o 'GLIBC_[0-9.]*' | grep -vqx 'GLIBC_2.17'; then \
	  echo "ERROR: needs a glibc newer than 2.17"; exit 1; fi

device: build/libshocker_theme.so

build/test_color.arm64: tests/test_color.c src/shocker_color.c | build
	$(CROSS)gcc $(CFLAGS) -static -o $@ $^ -lm

build/test_hooks.arm64: tests/test_hooks.c $(SRC) | build
	$(CROSS)gcc $(CFLAGS) -static -DSHOCKER_HOST_TEST -o $@ $^ -lpthread

qemu-test: build/test_color.arm64 build/test_hooks.arm64
	qemu-aarch64 ./build/test_color.arm64
	qemu-aarch64 ./build/test_hooks.arm64

# Loads the real AArch64 device library with LD_PRELOAD into a fake app,
# under qemu-aarch64: proves the hooks interpose libdrm and fail closed when
# the DRM device isn't real.
build/arm64/libdrm.so.2: tests/fake_libdrm.c | build
	mkdir -p build/arm64
	$(CROSS)gcc -O2 -fPIC -shared -Wl,-soname,libdrm.so.2 -o $@ $<

build/arm64/fake_app: tests/fake_app.c build/arm64/libdrm.so.2
	$(CROSS)gcc -O2 -o $@ $< -Lbuild/arm64 -l:libdrm.so.2

preload-smoke: build/libshocker_theme.so build/arm64/fake_app
	: > build/smoke.log
	SHOCKER_THEME_MODE=on SHOCKER_THEME_LOG=build/smoke.log SHOCKER_THEME_IGNORE_DISABLED=1 \
	  QEMU_SET_ENV=LD_PRELOAD=$(CURDIR)/build/libshocker_theme.so,LD_LIBRARY_PATH=$(CURDIR)/build/arm64 \
	  qemu-aarch64 -L /usr/aarch64-linux-gnu ./build/arm64/fake_app | tee build/smoke.out
	cat build/smoke.log
	grep -q 'loaded, mode=on' build/smoke.log
	grep -q 'turning theme OFF' build/smoke.log
	test "$$(grep -c 'kernel shows fb 10[01]' build/smoke.out)" = 3
	@echo "preload-smoke: PASS"

# The colour code built for this computer, for tools/make_theme_preview.py.
build/libshocker_color_host.so: src/shocker_color.c src/shocker_color.h | build
	$(CC) $(CFLAGS) -fPIC -shared -o $@ src/shocker_color.c

preview: build/libshocker_color_host.so
	python3 tools/make_theme_preview.py

# Copy the tested device library into dist/ (what the SD card ships).
dist: test device qemu-test preload-smoke
	mkdir -p dist
	cp build/libshocker_theme.so dist/libshocker_theme.so
	cd dist && sha256sum libshocker_theme.so > libshocker_theme.so.sha256

# Put the theme + the new autorun.sh into the SD card folders of the pack
# (firmware 1.4 card-root layout).
SDROOTS = ../../SD_CARD_READY ../fw1.4-root
sdcard: dist
	for d in $(SDROOTS); do \
	  mkdir -p "$$d/shocker-theme" && \
	  cp sdcard/autorun.sh "$$d/autorun.sh" && \
	  cp sdcard/shocker-theme/theme.conf "$$d/shocker-theme/theme.conf" && \
	  cp dist/libshocker_theme.so dist/libshocker_theme.so.sha256 "$$d/shocker-theme/"; \
	done

clean:
	rm -rf build

.PHONY: all test device qemu-test preload-smoke preview dist sdcard clean

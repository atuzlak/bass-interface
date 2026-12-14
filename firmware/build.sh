#!/usr/bin/env bash
# bass-(inter)face · prototype v1 — firmware build
#
#   bash build.sh            fetch pinned dependencies (first run), run the host
#                            tests, build all firmware variants, run the PIO
#                            programs in an emulator, check the images
#   bash build.sh clean      remove the build trees (keeps the downloads)
#   bash build.sh distclean  also remove the downloaded SDK, TinyUSB and compiler
#
# Nothing is installed system-wide. Everything that is downloaded goes into
# firmware/.deps/ (git-ignored):
#   pico-sdk   2.3.1   github.com/raspberrypi/pico-sdk   (commit checked)
#   TinyUSB    0.21.0  github.com/hathach/tinyusb        (commit checked)
#   picotool   2.3.1   fetched and built by the pico-sdk itself (UF2 conversion)
#                      + patches/tinyusb-0.21.0-bass-interface.patch (result hash checked)
#   xPack GNU Arm Embedded GCC 15.2.1-1.1 (SHA-256 checked). This pinned
#   compiler is the default, because only it reproduces release/SHA256SUMS.
#   BF_SYSTEM_TOOLCHAIN=1 uses an installed arm-none-eabi-gcc instead (the
#   release files are then not updated).
#
# Needed on the host: bash, git, curl, tar, sha256sum (or shasum), cmake >= 3.13,
# make (or ninja), a native C/C++ compiler (gcc or clang), python3.
# Optional: the project venv ../.venv (PIO emulation test).
#
# The script exits non-zero if any step fails; it never reports a build that
# did not happen.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

DEPS="$HERE/.deps"
BUILD="$HERE/build"
RELEASE="$HERE/release"

PICO_SDK_TAG="2.3.1"
PICO_SDK_COMMIT="079c6f39023649b154152db30f1d781e884879bc"
TINYUSB_TAG="0.21.0"
TINYUSB_COMMIT="dae3f9a366bfcddbf9dcf1b48d7500286a849539"
TINYUSB_PATCH="$HERE/patches/tinyusb-0.21.0-bass-interface.patch"
# SHA-256 of the two files the patch touches: as released / after the patch
TUSB_C_ORIG="347ac32ce077f8b34b6b21069afb1959f6eb89d8dc32d80c4a672a19ecabc8bc"
TUSB_H_ORIG="01f350443090d96a4503bc01f217758a0a8b396ed0564b5770ff27ac495b53ff"
TUSB_C_PATCHED="9b40d09ca1104f08959f260243b37e792654ac9f8ef880e033e853f26869cbb1"
TUSB_H_PATCHED="cd2d515e8daf467107d37d6e22db33596416c135f23af1e6e6ee81f766a1c73b"
PICOTOOL_COMMIT="2041936441b48a3cc53ae3da9e805229fe8f4e18"   # tag 2.3.1, fetched by the pico-sdk
XPACK_VERSION="15.2.1-1.1"
XPACK_BASE_URL="https://github.com/xpack-dev-tools/arm-none-eabi-gcc-xpack/releases/download/v${XPACK_VERSION}"
PIOEMU_VERSION="0.88.0"

FW_NAME="bass-interface-prototype-v1-fw2.0.0"

# Fixed timestamp for __DATE__/__TIME__ so that the same sources and tools give
# the same binary (2026-11-20 00:00:00 UTC, the date of firmware 2.0.0).
export SOURCE_DATE_EPOCH=1795132800

say()  { printf '\n==> %s\n' "$*"; }
die()  { printf '\nERROR: %s\n' "$*" >&2; exit 1; }

# ----------------------------------------------------------------------------
case "${1:-build}" in
  clean)     rm -rf "$BUILD"; echo "removed $BUILD"; exit 0 ;;
  distclean) rm -rf "$BUILD" "$DEPS"; echo "removed $BUILD and $DEPS"; exit 0 ;;
  build)     ;;
  *)         die "unknown argument '$1' (use: build.sh [clean|distclean])" ;;
esac

# ----------------------------------------------------------------------------
say "Checking host tools"
missing=""
for tool in git curl tar cmake python3; do
  command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
done
if command -v sha256sum >/dev/null 2>&1; then SHA256="sha256sum"
elif command -v shasum >/dev/null 2>&1; then SHA256="shasum -a 256"
else missing="$missing sha256sum"; fi
HOST_CC="${CC:-}"
if [ -z "$HOST_CC" ]; then
  if command -v gcc >/dev/null 2>&1; then HOST_CC=gcc
  elif command -v cc >/dev/null 2>&1; then HOST_CC=cc
  elif command -v clang >/dev/null 2>&1; then HOST_CC=clang
  else missing="$missing gcc-or-clang"; fi
fi
if command -v c++ >/dev/null 2>&1 || command -v g++ >/dev/null 2>&1 || command -v clang++ >/dev/null 2>&1; then :
else missing="$missing c++-compiler"; fi
if command -v ninja >/dev/null 2>&1; then GENERATOR="Ninja"
elif command -v make >/dev/null 2>&1; then GENERATOR="Unix Makefiles"
else missing="$missing make-or-ninja"; fi
[ -z "$missing" ] || die "missing host tools:$missing
Install them with your package manager (Debian/Ubuntu: sudo apt install git curl cmake make gcc g++ python3;
macOS: xcode-select --install && brew install cmake). See README.md."
echo "git $(git --version | awk '{print $3}'), $(cmake --version | head -1), host compiler: $($HOST_CC --version | head -1), generator: $GENERATOR"

JOBS="$( (command -v nproc >/dev/null 2>&1 && nproc) || sysctl -n hw.ncpu 2>/dev/null || echo 2)"

# ----------------------------------------------------------------------------
fetch_git() {   # name url tag commit
  local name="$1" url="$2" tag="$3" commit="$4" dir="$DEPS/$1" head=""
  if [ -d "$dir/.git" ]; then
    head="$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)"
  fi
  if [ "$head" != "$commit" ]; then
    say "Fetching $name $tag"
    rm -rf "$dir"
    git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$tag" "$url" "$dir" \
      || die "cannot clone $url (network?)"
    head="$(git -C "$dir" rev-parse HEAD)"
    [ "$head" = "$commit" ] || die "$name: tag $tag is at $head, expected $commit. Refusing to build with unverified sources."
  fi
  echo "$name $tag  $head"
}

mkdir -p "$DEPS"
say "Dependencies (pinned)"
fetch_git pico-sdk https://github.com/raspberrypi/pico-sdk "$PICO_SDK_TAG" "$PICO_SDK_COMMIT"
fetch_git tinyusb  https://github.com/hathach/tinyusb      "$TINYUSB_TAG"  "$TINYUSB_COMMIT"

# TinyUSB patch (feedback packet format hook for macOS, re-arm after an empty
# playback packet; see patches/README.md). Applied once, verified by hash.
sha_of() { $SHA256 "$1" | awk '{print $1}'; }
TUSB_C="$DEPS/tinyusb/src/class/audio/audio_device.c"
TUSB_H="$DEPS/tinyusb/src/class/audio/audio_device.h"
if [ "$(sha_of "$TUSB_C")" = "$TUSB_C_PATCHED" ] && [ "$(sha_of "$TUSB_H")" = "$TUSB_H_PATCHED" ]; then
  echo "tinyusb patch: already applied"
elif [ "$(sha_of "$TUSB_C")" = "$TUSB_C_ORIG" ] && [ "$(sha_of "$TUSB_H")" = "$TUSB_H_ORIG" ]; then
  git -C "$DEPS/tinyusb" apply "$TINYUSB_PATCH" || die "patches/$(basename "$TINYUSB_PATCH") does not apply to TinyUSB $TINYUSB_TAG"
  [ "$(sha_of "$TUSB_C")" = "$TUSB_C_PATCHED" ] && [ "$(sha_of "$TUSB_H")" = "$TUSB_H_PATCHED" ] \
    || die "TinyUSB audio driver has an unexpected content after patching"
  echo "tinyusb patch: applied and verified"
else
  die "TinyUSB audio driver in $DEPS/tinyusb is neither the released nor the patched file. Run: bash build.sh distclean"
fi

# ----------------------------------------------------------------------------
say "ARM compiler"
TOOLCHAIN_BIN=""
PINNED=1
if [ "${BF_SYSTEM_TOOLCHAIN:-0}" = "1" ]; then
  command -v arm-none-eabi-gcc >/dev/null 2>&1 \
    && [ -n "$(arm-none-eabi-gcc -print-file-name=nosys.specs 2>/dev/null | grep / || true)" ] \
    || die "BF_SYSTEM_TOOLCHAIN=1 but no usable arm-none-eabi-gcc (with newlib) is installed"
  PINNED=0
  TOOLCHAIN_BIN="$(dirname "$(command -v arm-none-eabi-gcc)")"
  echo "using the installed toolchain: $(arm-none-eabi-gcc --version | head -1)"
  echo "NOTE: not the pinned compiler; the files in release/ will not be touched."
else
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64)   XPACK_ARCH="linux-x64";    XPACK_SHA="da6a49ad4003944b823c6c93702a8787c922ab34bd7e918ec0eaf6933a9b1ff6" ;;
    Linux-aarch64)  XPACK_ARCH="linux-arm64";  XPACK_SHA="67980c7990eba7bb7ffdf39699102effd70889f5ac427be19a8c8a6c5fab2972" ;;
    Darwin-x86_64)  XPACK_ARCH="darwin-x64";   XPACK_SHA="5be906a5194c3173e145a58048e5607ffff947773237802b93e55e23c415f1b6" ;;
    Darwin-arm64)   XPACK_ARCH="darwin-arm64"; XPACK_SHA="574082d35e49a2bcbdc355836b2a3ae5e5bb3b9456c9f5e37177db2ab4aad870" ;;
    *) die "no pinned ARM toolchain for $(uname -s)-$(uname -m). Install arm-none-eabi-gcc (with newlib) yourself and re-run; on Windows use WSL2." ;;
  esac
  XPACK_DIR="$DEPS/toolchain/xpack-arm-none-eabi-gcc-$XPACK_VERSION"
  if [ ! -x "$XPACK_DIR/bin/arm-none-eabi-gcc" ]; then
    XPACK_FILE="xpack-arm-none-eabi-gcc-$XPACK_VERSION-$XPACK_ARCH.tar.gz"
    mkdir -p "$DEPS/dl" "$DEPS/toolchain"
    if [ ! -f "$DEPS/dl/$XPACK_FILE" ] || [ "$($SHA256 "$DEPS/dl/$XPACK_FILE" | awk '{print $1}')" != "$XPACK_SHA" ]; then
      say "Downloading $XPACK_FILE (about 300 MB)"
      curl --fail --location --silent --show-error -o "$DEPS/dl/$XPACK_FILE" "$XPACK_BASE_URL/$XPACK_FILE" \
        || die "download of $XPACK_BASE_URL/$XPACK_FILE failed"
    fi
    got="$($SHA256 "$DEPS/dl/$XPACK_FILE" | awk '{print $1}')"
    [ "$got" = "$XPACK_SHA" ] || die "checksum mismatch for $XPACK_FILE: got $got, expected $XPACK_SHA"
    rm -rf "$XPACK_DIR"
    tar -xzf "$DEPS/dl/$XPACK_FILE" -C "$DEPS/toolchain"
    [ -x "$XPACK_DIR/bin/arm-none-eabi-gcc" ] || die "toolchain archive did not contain bin/arm-none-eabi-gcc"
  fi
  TOOLCHAIN_BIN="$XPACK_DIR/bin"
  echo "using the pinned toolchain: $("$TOOLCHAIN_BIN/arm-none-eabi-gcc" --version | head -1)"
fi
export PATH="$TOOLCHAIN_BIN:$PATH"

# ----------------------------------------------------------------------------
say "Host tests (run on this computer, no hardware needed)"
mkdir -p "$BUILD/host"
HOST_CFLAGS="-std=c11 -O1 -Wall -Wextra -Werror -Wno-unused-parameter"

$HOST_CC $HOST_CFLAGS -I"$HERE/src" -o "$BUILD/host/test_audio_core" "$HERE/tests/test_audio_core.c"
"$BUILD/host/test_audio_core"

$HOST_CC $HOST_CFLAGS -I"$HERE/src" -o "$BUILD/host/test_clock_plan" "$HERE/tests/test_clock_plan.c"
"$BUILD/host/test_clock_plan"

$HOST_CC $HOST_CFLAGS -I"$HERE/src" -o "$BUILD/host/test_log" "$HERE/tests/test_log.c"
"$BUILD/host/test_log"

# No blocking output in the firmware sources: every log line goes through
# bf_log() (src/log.c: RAM ring, drained without waiting for the UART).
if grep -n -E '(^|[^_a-z])(printf|puts|putchar|uart_puts|uart_putc|uart_write_blocking|stdio_init_all)[[:space:]]*\(' "$HERE"/src/*.c "$HERE"/src/*.h; then
  die "blocking output call in src/ (use bf_log)"
fi

# descriptors: <2-channel-only> <feedback format: 0 by host, 1 forced 16.16, 2 forced 10.14>
for variant in "0 0" "1 0" "0 1" "0 2"; do
  set -- $variant
  $HOST_CC $HOST_CFLAGS -DCFG_TUSB_MCU=OPT_MCU_NONE -DTUP_DCD_ENDPOINT_MAX=16 \
    -DBF_CAPTURE_2CH_ONLY="$1" -DBF_FEEDBACK_FORMAT="$2" \
    -I"$HERE/src" -I"$HERE/third_party" -I"$DEPS/tinyusb/src" \
    -o "$BUILD/host/test_descriptors_$1_$2" \
    "$HERE/tests/test_descriptors.c" "$HERE/src/usb_descriptors.c" "$HERE/third_party/quirk_os_guessing.c"
  "$BUILD/host/test_descriptors_$1_$2"
done

# ----------------------------------------------------------------------------
build_variant() {   # build-dir target extra-cmake-args...
  local dir="$1" target="$2"; shift 2
  cmake -S "$HERE" -B "$dir" -G "$GENERATOR" \
    -DCMAKE_BUILD_TYPE=Release \
    -DPICO_SDK_PATH="$DEPS/pico-sdk" \
    -DPICO_TINYUSB_PATH="$DEPS/tinyusb" \
    -DPICO_TOOLCHAIN_PATH="$TOOLCHAIN_BIN" \
    -DPICOTOOL_FETCH_FROM_GIT_PATH="$DEPS/picotool" \
    "$@" > "$dir.configure.log" 2>&1 || { tail -40 "$dir.configure.log"; die "CMake configuration failed (full log: $dir.configure.log)"; }
  cmake --build "$dir" --parallel "$JOBS" > "$dir.build.log" 2>&1 || { tail -60 "$dir.build.log"; die "compilation failed (full log: $dir.build.log)"; }
  if grep -n "warning:" "$dir.build.log" | grep -q -e "$HERE/src/" -e "$HERE/third_party/" -e "class/audio/audio_device"; then
    grep -n "warning:" "$dir.build.log" | grep -e "$HERE/src/" -e "$HERE/third_party/" -e "class/audio/audio_device"
    die "compiler warnings in the firmware sources or the patched TinyUSB audio driver"
  fi
  local pt; pt="$(git -C "$DEPS/picotool/picotool-src" rev-parse HEAD 2>/dev/null || true)"
  [ "$pt" = "$PICOTOOL_COMMIT" ] || die "picotool fetched by the pico-sdk is at '$pt', expected $PICOTOOL_COMMIT"
  [ -s "$dir/$target.uf2" ] || die "$dir/$target.uf2 was not produced"
  [ -s "$dir/$target.elf" ] || die "$dir/$target.elf was not produced"
}

mkdir -p "$BUILD"
say "Building the firmware (4 capture channels + 2-channel alternate setting)"
build_variant "$BUILD/fw" bass_interface -DBF_CAPTURE_2CH_ONLY=OFF
say "Building the fallback firmware (2-in / 2-out only)"
build_variant "$BUILD/fw-2in2out" bass_interface_2in2out -DBF_CAPTURE_2CH_ONLY=ON
say "Building the fallback firmwares with a fixed feedback format (16.16 / 10.14)"
build_variant "$BUILD/fw-fb1616" bass_interface -DBF_CAPTURE_2CH_ONLY=OFF -DBF_FEEDBACK_FORMAT=1
build_variant "$BUILD/fw-fb1014" bass_interface -DBF_CAPTURE_2CH_ONLY=OFF -DBF_FEEDBACK_FORMAT=2
echo "picotool $PICOTOOL_COMMIT (verified)"

# ----------------------------------------------------------------------------
say "PIO I2S programs in the emulator (clock generation, framing, bit alignment, timing margin)"
VENV_PY="$HERE/../.venv/bin/python"
if [ -x "$VENV_PY" ]; then
  if ! "$VENV_PY" -c "import pioemu" >/dev/null 2>&1; then
    echo "installing rp2040-pio-emulator $PIOEMU_VERSION into the project venv"
    "$VENV_PY" -m pip install --quiet "rp2040-pio-emulator==$PIOEMU_VERSION" \
      || die "cannot install rp2040-pio-emulator into ../.venv"
  fi
  "$VENV_PY" "$HERE/tests/test_pio_i2s.py" "$BUILD/fw/i2s.pio.h"
else
  echo "SKIPPED: the project venv ../.venv does not exist (run scripts/setup_tools.sh, or:"
  echo "         python3 -m venv ../.venv && ../.venv/bin/pip install rp2040-pio-emulator==$PIOEMU_VERSION)."
  echo "         The firmware itself was built; only this emulation test did not run."
fi

# ----------------------------------------------------------------------------
say "Checking the images"
check_image() {   # label elf uf2
  local label="$1" elf="$2" uf2="$3"
  # UF2: 512-byte blocks, magic 0x0A324655 / 0x9E5D5157, RP2040 family ID 0xe48bff56
  python3 - "$uf2" "$label" <<'PY'
import struct, sys
data = open(sys.argv[1], "rb").read()
assert len(data) % 512 == 0 and len(data) > 0, "UF2 size is not a multiple of 512"
n = len(data) // 512
lo, hi = 1 << 32, 0
for i in range(n):
    m0, m1, flags, addr, size, blk, total, fam = struct.unpack_from("<8I", data, i * 512)
    assert m0 == 0x0A324655 and m1 == 0x9E5D5157, "bad UF2 magic in block %d" % i
    assert struct.unpack_from("<I", data, i * 512 + 508)[0] == 0x0AB16F30, "bad UF2 end magic"
    assert fam == 0xE48BFF56, "family ID is not RP2040"
    assert blk == i and total == n, "block numbering"
    lo, hi = min(lo, addr), max(hi, addr + size)
assert lo == 0x10000000, "image does not start at the beginning of the flash"
assert hi - lo <= 2 * 1024 * 1024, "image larger than the 2 MB flash"
print("  %-9s UF2 %d bytes, %d blocks, flash 0x%08x..0x%08x (%d bytes of 2097152)" % (sys.argv[2] + ":", len(data), n, lo, hi, hi - lo))
PY
  arm-none-eabi-size "$elf" | tail -1 | awk '{printf "            code+data %d bytes, zero-initialised RAM %d bytes (all of it runs from RAM: 264 kB)\n", $1+$2, $3}'
}
check_image default "$BUILD/fw/bass_interface.elf" "$BUILD/fw/bass_interface.uf2"
check_image 2in2out "$BUILD/fw-2in2out/bass_interface_2in2out.elf" "$BUILD/fw-2in2out/bass_interface_2in2out.uf2"
check_image fb1616 "$BUILD/fw-fb1616/bass_interface.elf" "$BUILD/fw-fb1616/bass_interface.uf2"
check_image fb1014 "$BUILD/fw-fb1014/bass_interface.elf" "$BUILD/fw-fb1014/bass_interface.uf2"
cmp -s "$BUILD/fw/bass_interface.bin" "$BUILD/fw-fb1616/bass_interface.bin" && die "feedback build option has no effect"
cmp -s "$BUILD/fw-fb1014/bass_interface.bin" "$BUILD/fw-fb1616/bass_interface.bin" && die "feedback build option has no effect"

# The strings a host will see must be in the image.
for s in "bass-(inter)face prototype v1" "firmware 2.0.0"; do
  grep -q -a -- "$s" "$BUILD/fw/bass_interface.bin" || die "string '$s' not found in the firmware image"
done
# The SDK's blocking UART stdio driver must not be linked (it would stall the
# main loop for longer than the playback lead; src/log.c replaces it).
for elf in "$BUILD/fw/bass_interface.elf" "$BUILD/fw-2in2out/bass_interface_2in2out.elf" \
           "$BUILD/fw-fb1616/bass_interface.elf" "$BUILD/fw-fb1014/bass_interface.elf"; do
  # (symbols into a file first: "nm | grep -q" would trip over pipefail)
  arm-none-eabi-nm "$elf" > "$elf.nm" || die "arm-none-eabi-nm failed on $elf"
  if grep -q -e "stdio_uart" -e "stdio_usb" -e "uart_write_blocking" -e "uart_putc" "$elf.nm"; then
    die "$(basename "$(dirname "$elf")"): the image contains a blocking stdio / UART output function"
  fi
  grep -q " bf_log_task$" "$elf.nm" || die "$(basename "$(dirname "$elf")"): bf_log_task is missing from the image"
done
echo "  no blocking stdio / UART output function in any image; log goes through bf_log_task"
# Nothing of the earlier converter (PCM1865, I2C) may be left in the image.
if grep -q -a -i -e "pcm1865" -e "i2c" "$BUILD/fw/bass_interface.bin"; then
  die "the firmware image still contains PCM1865 / I2C code or strings"
fi

# ----------------------------------------------------------------------------
say "Release files"
if [ "$PINNED" = "1" ]; then
  mkdir -p "$RELEASE"
  copy_if_changed() {
    if [ -f "$2" ] && cmp -s "$1" "$2"; then echo "  unchanged: ${2#$HERE/}"; else cp "$1" "$2"; echo "  updated:   ${2#$HERE/}"; fi
  }
  copy_if_changed "$BUILD/fw/bass_interface.uf2"                 "$RELEASE/$FW_NAME.uf2"
  copy_if_changed "$BUILD/fw-2in2out/bass_interface_2in2out.uf2" "$RELEASE/$FW_NAME-2in2out.uf2"
  copy_if_changed "$BUILD/fw-fb1616/bass_interface.uf2"          "$RELEASE/$FW_NAME-fb1616.uf2"
  copy_if_changed "$BUILD/fw-fb1014/bass_interface.uf2"          "$RELEASE/$FW_NAME-fb1014.uf2"
  ( cd "$RELEASE" && $SHA256 "$FW_NAME.uf2" "$FW_NAME-2in2out.uf2" "$FW_NAME-fb1616.uf2" "$FW_NAME-fb1014.uf2" > SHA256SUMS.new )
  copy_if_changed "$RELEASE/SHA256SUMS.new" "$RELEASE/SHA256SUMS"; rm -f "$RELEASE/SHA256SUMS.new"
  sed 's/^/  /' "$RELEASE/SHA256SUMS"
else
  echo "  not updated (built with the system compiler); the images are in build/fw*/"
fi

say "Done. Flash release/$FW_NAME.uf2 (see README.md)."

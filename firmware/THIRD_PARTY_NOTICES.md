# bass-(inter)face · prototype v1 — Firmware: third-party notices

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 · firmware 2.0.0 |
| Document | Licences of the firmware and of the code contained in `release/*.uf2` |

The firmware sources in `src/`, `tests/`, `boards/`, `build.sh` and `CMakeLists.txt` are under the MIT licence
(`LICENSE`), except where a file header says otherwise. The UF2 files in `release/` are built from those sources
and contain code of the following projects. Their licence texts are in the source trees that `build.sh` fetches
into `.deps/` and are reproduced by reference here; anyone passing the UF2 files on must keep these notices.

| Component | Version | Licence | Copyright | Where |
|---|---|---|---|---|
| Raspberry Pi pico-sdk (runtime, hardware libraries, second-stage boot loader, linker script) | 2.3.1 | BSD-3-Clause | © 2020 Raspberry Pi (Trading) Ltd. | `.deps/pico-sdk/LICENSE.TXT` |
| TinyUSB (USB device stack, audio and DFU-runtime class drivers), with the patch in `patches/` | 0.21.0 | MIT | © 2018 Ha Thach (tinyusb.org) and contributors | `.deps/tinyusb/LICENSE` |
| `third_party/quirk_os_guessing.c/.h` (unmodified, from TinyUSB 0.18.0 `examples/device/uac2_speaker_fb/src/`) | 0.18.0 | MIT | © 2024 HiFiPhile | file headers |
| newlib C library parts linked from the compiler distribution (xPack GNU Arm Embedded GCC) | 15.2.1-1.1 | BSD-style licences (newlib `COPYING.NEWLIB`); libgcc under GPL-3.0 with the GCC Runtime Library Exception | Red Hat and others; Free Software Foundation | compiler archive |
| `pico_sdk_import.cmake` (build file, not in the image) | 2.3.1 | BSD-3-Clause | © 2020 Raspberry Pi (Trading) Ltd. | file header |
| `boards/bass_interface.h` (derived from the SDK's board headers) | – | BSD-3-Clause | file header | – |
| `src/i2s.pio`, program `i2s_master`: written for this board, after the two-instructions-per-bit / side-set clock pattern of the `audio_i2s` program in Raspberry Pi pico-extras (`src/rp2_common/pico_audio_i2s/audio_i2s.pio`); no code copied | – | MIT (this file); the pattern's origin is BSD-3-Clause | © 2020 Raspberry Pi (Trading) Ltd. for pico-extras | file header |

Tools used for building and testing only (not contained in the image): picotool 2.3.1 (BSD-3-Clause),
rp2040-pio-emulator 0.88.0 (Apache-2.0), CMake, GCC.

BSD-3-Clause (pico-sdk), as required for binary redistribution:

> Redistribution and use in source and binary forms, with or without modification, are permitted provided that the
> following conditions are met: 1. Redistributions of source code must retain the above copyright notice, this list
> of conditions and the following disclaimer. 2. Redistributions in binary form must reproduce the above copyright
> notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided
> with the distribution. 3. Neither the name of the copyright holder nor the names of its contributors may be used
> to endorse or promote products derived from this software without specific prior written permission.
>
> THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES,
> INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
> DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
> SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
> SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
> WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE
> USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

The MIT licence text (TinyUSB, the OS-guessing file) is the one in `LICENSE`, with the copyright lines of the table.

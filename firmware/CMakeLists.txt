# bass-(inter)face · prototype v1 — firmware build (RP2040, pico-sdk + TinyUSB)
#
# Normally driven by ./build.sh, which fetches the pinned SDK, TinyUSB and
# compiler and then calls CMake with PICO_SDK_PATH, PICO_TINYUSB_PATH and
# PICO_TOOLCHAIN_PATH set. See README.md.

cmake_minimum_required(VERSION 3.13...3.31)

set(PICO_PLATFORM rp2040)
set(PICO_BOARD bass_interface)
set(PICO_BOARD_HEADER_DIRS ${CMAKE_CURRENT_LIST_DIR}/boards)

include(pico_sdk_import.cmake)

project(bass_interface C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

pico_sdk_init()

# ---- build variants ---------------------------------------------------------
option(BF_CAPTURE_2CH_ONLY "Fallback firmware: describe a 2-in/2-out device only (no 4-channel capture format)" OFF)
set(BF_ALT2_FIRST_CHANNEL 0 CACHE STRING "2-channel capture format carries ADC channels 1/2 (0) or 3/4 (2)")
set(BF_FEEDBACK_FORMAT 0 CACHE STRING "Feedback endpoint: 0 = by host (macOS 10.14/3 bytes, others 16.16/4 bytes), 1 = always 16.16, 2 = always 10.14")

if(BF_CAPTURE_2CH_ONLY)
  set(BF_TARGET bass_interface_2in2out)
  set(BF_2CH 1)
else()
  set(BF_TARGET bass_interface)
  set(BF_2CH 0)
endif()

add_executable(${BF_TARGET}
  src/main.c
  src/audio.c
  src/i2s.c
  src/log.c
  src/usb_descriptors.c
  third_party/quirk_os_guessing.c
)

pico_generate_pio_header(${BF_TARGET} ${CMAKE_CURRENT_LIST_DIR}/src/i2s.pio)

target_include_directories(${BF_TARGET} PRIVATE ${CMAKE_CURRENT_LIST_DIR}/src ${CMAKE_CURRENT_LIST_DIR}/third_party)

target_compile_definitions(${BF_TARGET} PRIVATE
  BF_CAPTURE_2CH_ONLY=${BF_2CH}
  BF_ALT2_FIRST_CHANNEL=${BF_ALT2_FIRST_CHANNEL}
  BF_FEEDBACK_FORMAT=${BF_FEEDBACK_FORMAT}
  PICO_DEFAULT_UART_BAUD_RATE=115200
)

target_compile_options(${BF_TARGET} PRIVATE -Wall -Wextra -Wno-unused-parameter)

target_link_libraries(${BF_TARGET} PRIVATE
  pico_stdlib
  pico_unique_id
  pico_bootrom
  hardware_clocks
  hardware_dma
  hardware_pio
  hardware_timer
  hardware_uart
  hardware_watchdog
  tinyusb_device
)

# The whole program runs from RAM (about 65 kB of 264 kB): no flash access
# after start-up, so interrupt latency does not depend on the XIP cache and
# the flash interface speed does not matter.
pico_set_binary_type(${BF_TARGET} copy_to_ram)

# No SDK stdio driver at all: the SDK's UART stdio blocks while the UART FIFO
# is full, which would stall the main loop for longer than the playback lead.
# The log is written by src/log.c (RAM ring, drained without waiting).
pico_enable_stdio_uart(${BF_TARGET} 0)
pico_enable_stdio_usb(${BF_TARGET} 0)

pico_set_program_name(${BF_TARGET} "bass-(inter)face")
pico_set_program_version(${BF_TARGET} "prototype v1 / firmware 2.0.0")
pico_set_program_description(${BF_TARGET} "USB Audio Class 2.0 bridge: 2 x PCM1808 + PCM5102A, 48 kHz / 24 bit, 2 out / 4 in")

# .uf2, .bin, .hex, .dis, .map
pico_add_extra_outputs(${BF_TARGET})

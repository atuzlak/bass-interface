# bass-(inter)face · prototype v1 — Patch to TinyUSB 0.21.0

`tinyusb-0.21.0-bass-interface.patch` is applied by `build.sh` to the pinned TinyUSB checkout
(`.deps/tinyusb`, commit `dae3f9a3`). `build.sh` checks the SHA-256 of the two touched files before and after
and stops if the patch does not apply or the result differs. Kept unchanged from the premium-v1 firmware
(decision C-F06 in `DECISIONS.md`).

It changes `src/class/audio/audio_device.c` / `.h` in two places:

1. **Feedback packet format hook.** TinyUSB 0.21.0 always sends the explicit feedback value of a
   UAC2 function as 16.16 in 4 bytes. A new weak callback `tud_audio_feedback_format_cb()` lets the application
   write the packet itself; the firmware uses it to send 10.14 in 3 bytes to macOS (USB 2.0 §5.12.4.2 format for
   full speed). Without an application callback the behaviour is unchanged.
2. **Re-arm after an empty playback packet.** A zero-length isochronous OUT packet made
   the driver return before scheduling the next receive, which stopped playback until the stream was reopened.
   Empty packets are now skipped and the endpoint is armed again.

To refresh the patch for another TinyUSB version: edit the files in `.deps/tinyusb`, run
`git -C .deps/tinyusb diff > patches/<name>.patch`, and update the four hashes and the tag in `build.sh`.

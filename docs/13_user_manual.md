# bass-(inter)face · prototype v1 — Bedienungsanleitung / User manual

| | |
|---|---|
| Product / version | bass-(inter)face · **prototype v1** — S/N: ________ |
| Document | `docs/13_user_manual.md` [SPEC 36] — German first, English second; each half fits one A5 page (print 2 A5 pages, or 1 A4 sheet folded) |
| Phase / date | docs · 2026-11-23 |
| Manufacturer / Hersteller | **<name, address, e-mail>** (placeholder: fill in before the unit is given to anybody, `docs/12_compliance.md` §9) |

---

## Deutsch

**bass-(inter)face** ist ein USB-Audio-Interface für E-Bass: analoger Eingang mit Pegelanzeige, Kopfhörer- und Monitorausgänge, DI-Ausgang (XLR) und USB-Audio zum Computer. Prototyp v1, nur für den Eigengebrauch des Herstellers; **kein CE-Zeichen**. Nur für den Gebrauch in Innenräumen, 0–40 °C.

**Strom:** Das Gerät ist eingeschaltet, sobald USB-C Strom liefert (Computer, USB-Netzteil oder Powerbank). Kein Schalter. Eingangswert: **5 V ⎓ 0,5 A** (typisch 0,25 A). Die Bass-Signale zu Kopfhörer und Monitoren funktionieren auch ohne Computer.

**Vorne (von links):** Schalter **−10 dB / 0 dB** (Pad, für aktive Bässe: oben = −10 dB) · LED „Bass eingesteckt" · Buchse **BASS** (6,35 mm, Instrument) · **GAIN** (0 … +40 dB) · Pegelanzeige **−36 / −24 / −12 / −6 / CLIP** (rot = übersteuert, hält kurz) · **MIX** (links **BASS** = nur Bass direkt, rechts **USB** = nur Computer; kein Rastpunkt in der Mitte) · **VOLUME** (Kopfhörer und LINE-Ausgänge) · Schalter **HIGH / LOW** (Kopfhörerverstärkung) · Buchse **PHONES** (6,35 mm Stereo).
**Hinten:** **USB-C** · **LINE R**, **LINE L** (6,35 mm Mono, unsymmetrisch, für Aktivmonitore; werden stumm, solange ein Kopfhörer steckt) · **GND LIFT** (Schiebeschalter: **LIFT** trennt Pin 1 des DI-Ausgangs bei Brummen) · **DI OUT** (XLR, symmetrisch, Mikrofonpegel; Phantomspeisung schadet nicht).

**Kopfhörer:** **LOW** für In-Ears und Kopfhörer bis etwa 80 Ω; **HIGH** für 150–300 Ω. HIGH mit niederohmigen Kopfhörern kann bei voller Lautstärke verzerren.

**Einstellen:** VOLUME ganz zu. Bass einstecken, spielen, GAIN so einstellen, dass die gelbe LED (−6) bei harten Anschlägen nur kurz aufleuchtet und CLIP nie. Dann VOLUME langsam aufdrehen.

**Computer:** Treiberlos (macOS, Linux, Windows 10/11), 24 bit, 48 kHz. Ausgabe 2 Kanäle. Aufnahmekanäle: **1 = Bass** (nach GAIN), **2 = Bass vor Pad und GAIN** (Sicherheitsspur, mindestens 5 dB leiser), **3/4 = was Sie hören** (Monitormix L/R, für Streaming). Für den Monitormix in der Aufnahmesoftware die Kanäle 3/4 wählen. Firmware-Update über USB: siehe `firmware/README.md`.

**Sicherheitshinweise**
- **Gehör:** Der Kopfhörerausgang kann sehr laut sein. **Vor dem Einstecken und Einschalten VOLUME ganz zudrehen**, dann langsam aufdrehen. Nicht lange mit hoher Lautstärke hören.
- **Das Gerät nicht öffnen, solange es angeschlossen ist.** Keine vom Benutzer zu wartenden Teile.
- **Nur USB-Stromquellen verwenden, die den USB-Spezifikationen entsprechen** (Computer, geprüfte USB-Netzteile, Powerbanks).
- Vor Nässe, Hitze und direkter Sonne schützen; Lüftung nicht nötig, aber nicht abdecken.

**Pflege:** Mit einem trockenen, weichen Tuch reinigen. Keine Lösungsmittel. Schalter und Regler gelegentlich betätigen.

**Entsorgung:** ![bin] Das Symbol der durchgestrichenen Mülltonne bedeutet: **nicht in den Hausmüll.** Das Gerät bei einer Sammelstelle für Elektro- und Elektronikgeräte oder beim Händler zurückgeben (Schweiz: kostenlose Rückgabe an allen Verkaufsstellen solcher Geräte; EU: kommunale Sammelstellen).

**Hersteller:** <name, address, e-mail> · **Seriennummer:** siehe Rückseite (S/N) · bass-(inter)face · prototype v1

---

## English

**bass-(inter)face** is a USB audio interface for electric bass: analog input with level meter, headphone and monitor outputs, DI output (XLR) and USB audio to a computer. Prototype v1, for the maker's own use only; **no CE mark**. For indoor use only, 0–40 °C.

**Power:** The unit is on whenever USB-C supplies power (computer, USB charger or power bank). No switch. Input rating: **5 V ⎓ 0.5 A** (typically 0.25 A). Bass to headphones and monitors works without a computer.

**Front (left to right):** toggle **−10 dB / 0 dB** (pad for active basses: up = −10 dB) · LED "bass connected" · jack **BASS** (6.35 mm, instrument) · **GAIN** (0 … +40 dB) · meter **−36 / −24 / −12 / −6 / CLIP** (red = overload, held briefly) · **MIX** (left **BASS** = direct bass only, right **USB** = computer only; no centre click) · **VOLUME** (headphones and LINE outputs) · toggle **HIGH / LOW** (headphone gain) · jack **PHONES** (6.35 mm stereo).
**Rear:** **USB-C** · **LINE R**, **LINE L** (6.35 mm mono, unbalanced, for active monitors; muted while headphones are plugged in) · **GND LIFT** (slide switch: **LIFT** disconnects pin 1 of the DI output against hum) · **DI OUT** (XLR, balanced, mic level; phantom power does no harm).

**Headphones:** **LOW** for in-ears and headphones up to about 80 Ω; **HIGH** for 150–300 Ω. HIGH with low-impedance headphones may distort at full volume.

**Setting up:** VOLUME fully down. Plug in the bass, play, set GAIN so that the amber LED (−6) flashes only on hard notes and CLIP never lights. Then turn VOLUME up slowly.

**Computer:** driverless (macOS, Linux, Windows 10/11), 24 bit, 48 kHz. Playback 2 channels. Recording channels: **1 = Bass** (after GAIN), **2 = Bass before pad and GAIN** (safety track, at least 5 dB lower), **3/4 = what you hear** (monitor mix L/R, for streaming). Select channels 3/4 in your recording software to record the monitor mix. Firmware update over USB: see `firmware/README.md`.

**Safety**
- **Hearing:** the headphone output can be very loud. **Turn VOLUME fully down before plugging in and powering up**, then turn it up slowly. Do not listen at high volume for long.
- **Do not open the unit while it is connected.** No user-serviceable parts inside.
- **Use only USB power sources that meet the USB specifications** (computers, approved USB chargers, power banks).
- Protect from moisture, heat and direct sunlight; do not cover it.

**Care:** clean with a dry, soft cloth. No solvents. Operate the switches and knobs now and then.

**Disposal:** ![bin] The crossed-out wheeled bin means: **do not put in household waste.** Return the unit to a collection point for electrical and electronic equipment or to a retailer (Switzerland: free return at any shop that sells such equipment; EU: municipal collection points).

**Manufacturer:** <name, address, e-mail> · **Serial number:** see rear panel (S/N) · bass-(inter)face · prototype v1

---

*Notes for printing (not part of the printed manual):* `![bin]` stands for the crossed-out wheeled-bin symbol (EN 50419); place the official artwork there when printing. Replace both manufacturer placeholders and write the serial number in the header. The technical figures behind the text: gain 0 … +40 dB (`docs/04_schematic_notes.md` §3), headphone guidance (architecture open item O15, risk P15; the panel shows only HIGH / LOW, so the impedance ranges are given here), capture channels (firmware FO-8), line mute [9], idle current 243 mA typical (`04` §9.5).

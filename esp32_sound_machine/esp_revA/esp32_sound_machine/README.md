# ESP32-S3 sound machine — revision A

**Fully routed revision-A prototype; not production-validated hardware.** Created and routed using the KiCad MCP server, with Freerouting for remaining signals. Open `esp32_sound_machine.kicad_pro` or the root `esp32_sound_machine.kicad_sch`. KiCad 10 was used.

**Final checks, 2026-11-30, outward-connector update:** PCB DRC **0 errors / 0 warnings / 0 unconnected pads / 0 schematic-parity issues**, both with saved fills and an independent DRC refill. Schematic ERC: **0 errors / 0 warnings**. See `final_drc.rpt`, `final_drc_refilled.rpt`, `final_drc_native.json`, `final_erc.json`, `board_audit.json` and `validation.txt`.

**Do not reuse the earlier manufacturing upload.** J1 now faces north and has
**GND left / +5 V right**. J2 faces east; USB J3 faces west. J4 is a right-angle
header facing west, moved inboard to clear the mounting hole and USB connector;
its top-to-bottom order is **3V3, RX, TX, GND**. J5/J6 are right-angle JST XH
**S2B/S3B** parts facing east, with approximately 3.2/3.7 mm housing overhang.
All wire exits face outward. Allow additional mating-plug/cable clearance.
Connector pin numbers and GPIO assignments are unchanged.

The 0.15 mm routing/clearance minima and named net classes were recovered from
the known-good `2026-11-22_222704` project backup. The prior release project had
lost those settings despite its documentation. No DRC/ERC findings were suppressed
to accommodate the connector changes.

## Design

- External regulated **5 V ±5%, 3 A** power; fused input, reverse-polarity MOSFET and transient protection.
- ESP32-S3-WROOM-1-N16R8: 16 MB flash, 8 MB PSRAM, antenna and 40 MHz crystal inside the module. No external crystal or crystal load capacitors are needed.
- ESP32 reads MP3/WAV files from microSD or a partition in its on-module flash, decodes in software, and drives a MAX98357A I²S amplifier.
- Four active-low momentary controls: MODE, NEXT, VOLUME and LIGHT.
- A separate **latching** POWER pushbutton disconnects the load supply. This is not a momentary soft-power circuit.
- Native USB-C programming, with ESD protection, CC resistors, USB series resistors, reset and boot buttons.
- 5 V AHCT buffer, 330-ohm data resistor and bulk capacitance for an external addressable LED ring.

**Architecture assumption:** the DFPlayer is replaced by the microSD socket. Its analog DAC/speaker outputs cannot connect to the digital MAX98357A input. Keeping the DFPlayer requires a different audio architecture.

## Files

| File | Contents |
|---|---|
| `esp32_sound_machine.kicad_sch` | Overview and four linked circuit sheets |
| `power.kicad_sch` | Input protection, off-board power switch and 3.3 V buck |
| `mcu_usb.kicad_sch` | MCU, reset/boot, USB and UART service header |
| `audio_sd.kicad_sch` | I²S amplifier and microSD socket |
| `controls_led.kicad_sch` | Four buttons and LED-ring interface |
| `esp32_sound_machine.pdf` | Printable five-page schematic |
| `bom.csv` | Grouped purchasing BOM, including off-board SW1 |
| `sourcing.md` | Supplier links, availability caveats and substitutions |
| `esp32_sound_machine.net` | Exported XML netlist |
| `SoundMachine.kicad_sym`, `sym-lib-table` | Portable off-board switch symbol; not a custom physical component |
| `validation.txt` | Connectivity and footprint checks |
| `esp32_sound_machine.kicad_pcb` | Fully routed 90 × 70 mm, four-layer PCB |
| `SoundMachine.pretty/`, `fp-lib-table` | ESP32 footprint without via-in-pad drills; edge-connector artwork variants with unchanged standard pad geometry |
| `fabrication/esp32_sound_machine_revA_prototype_gerbers.zip` | Four copper layers, masks, silkscreens and PTH/NPTH drills |
| `assembly/` | Placement CSVs, top-side assembly PDF and paste Gerber |
| `assembly/jlcpcb/` | JLCPCB SMT BOM/CPL and unmatched-parts review list |
| `review/` | STEP model, copper-layer PDF and top-copper image |
| `manufacturing.md` | Stackup target, fabrication settings and prototype bring-up checklist |
| `audit_board.py`, `board_audit.json` | Read-only physical/routing checks and recorded results |

The board has **70 electrical footprints plus four mounting holes, 473 track segments and 176 tented vias**. F.Cu/B.Cu carry routing; In1.Cu is the ground reference and In2.Cu distributes switched 5 V. The module antenna keepout applies to every copper layer. The four user controls are along the lower edge. Reference designators are on F.Fab; functional labels are on the manufactured silkscreen.

Read `manufacturing.md` before ordering. The fabricator must confirm the proposed stackup/USB impedance, and the assembler must check placement rotations and footprints. Supplier stock has not been reserved or live-verified. Earlier `placement_drc.rpt`, `preroute_drc.rpt`, `routed_drc.rpt`, the DSN/SES files and `routing_baseline.kicad_pcb` are **historical routing artifacts**, not release inputs.

## Connections

| Connector | Pin assignment |
|---|---|
| J1 power input | 1 = +5 V, 2 = GND |
| J2 power switch | 1 = protected input, 2 = switched main supply; wire SW1 across these pins |
| J3 USB-C | Programming/data only; **does not power the board** |
| J4 UART service | 1 = GND, 2 = MCU TX, 3 = MCU RX, 4 = 3.3 V reference |
| J5 speaker | 1 = SPK+, 2 = SPK−; **neither is ground** |
| J6 LED ring | 1 = +5 V, 2 = DIN, 3 = GND; confirm the actual ring's wire order |
| J7 microSD | Hirose DM3AT-SF-PEJM5 socket, SPI mode, 3.3 V only |

The JST headers require mating housings/contacts or compatible premade cables; these are not PCB components in `bom.csv`. Do not externally power J4.

## GPIO / firmware contract

| Function | ESP32-S3 GPIO |
|---|---:|
| microSD CS / MOSI / CLK / MISO | 4 / 5 / 6 / 7 |
| I²S BCLK / LRCLK / DOUT | 8 / 9 / 10 |
| Amplifier enable | 11 |
| LED-ring data | 12 |
| MODE / NEXT / VOLUME / LIGHT | 13 / 14 / 15 / 16 |
| microSD card detect | 17 |
| USB VBUS presence | 18 |
| USB D− / D+ | 19 / 20 |
| UART TX / RX | 43 / 44 |
| BOOT | 0 |

- Keep GPIO35/36/37 unused; these are reserved by the N16R8 octal PSRAM configuration.
- Buttons have 10 kΩ pull-ups and 100 nF capacitors. Add 20–30 ms software debounce.
- The PCB firmware's MODE cycles Music / live Rain / Internet; storage is selected in the web UI. VOLUME adds 20%, wraps to mute after 100%; NEXT advances local music.
- Use a filesystem partition for flash audio; the full 16 MB is not available after firmware/OTA partitions.
- Downmix stereo files to mono in software and duplicate to both I²S channels. AMP_ENABLE high selects the amplifier's left channel; low shuts it down. Gain is strapped to 12 dB.
- Start valid I²S clocks/data, then enable the amplifier. Mute/shut down before stopping clocks.
- Start at low digital volume. Verify the existing Gikfun speaker's continuous power rating; full-scale amplifier output may exceed it. Use a 4 Ω speaker rated at least 3 W for unrestricted output.
- The DM3AT detection switch is **closed without a card and open with a card**: SD_DETECT high means inserted. Debounce detection.
- LIGHT/LED effects are not implemented in the current PCB firmware. GPIO12 is held low, which does not itself transmit a black frame or disconnect ring power.
- This draft assumes **16 WS2812B-compatible RGB pixels**, up to about 0.96 A full-white. Larger rings, RGBW rings and other protocols require a new power/data review.
- USB is self-powered: turn on the external supply before programming. Handle VBUS attach/detach in firmware; do not assert a USB device pull-up when VBUS is absent.
- ROM download recovery: hold BOOT, tap RESET, release BOOT, then flash through native USB. A 3.3 V USB-UART adapter on J4 is a backup.
- POWER removes power immediately. Save settings when they change, not after detecting power-off.

**PCB firmware is maintained separately:** `~/Github/Arduino-IDE-Projects/esp32_Mp3-PCB/esp32_Mp3-PCB.ino`, version `simple-player-v2.5-pcb`. It passes ten host test suites and an ESP32-S3/16 MB/OPI compile, including a GPIO/netlist comparison. It adds GPIO11 amplifier gating, mono downmix and NEXT support. It does not yet implement lighting effects, SD hot-plug, or VBUS-aware USB attachment control. Firmware is not bundled in this PCB design ZIP; physical bring-up remains required.

## PCB implementation and review requirements

1. Place the module antenna at the PCB edge. Follow Espressif's antenna clearance/keepout on **all copper layers**; keep the speaker, LED wiring and enclosure metal away.
2. Use a continuous ground return. Keep the buck's IN-capacitor/GND and SW/inductor loops compact; put C6 directly at BST/SW. Sense 3.3 V after L1, away from SW.
3. Put C11 at U1's 3.3 V supply; C30/C31 at U3's supply pins; C54 at U4; C33/C34 at the card socket.
4. Both VDD pins and all ground pins of U3 must be connected. Solder exposed pad 17 to GND with adequate thermal copper; choose a thermal-via implementation compatible with assembly.
5. Route USB as a short, matched 90 Ω differential pair over ground. Put ESD protection at J3 and R14/R15 near U1; keep duplicated connector data-pin stubs short.
6. Route the SPI clock damping resistor near the MCU. Keep SPI and I²S away from amplifier output and buck switch-node traces.
7. Route high-current LED and amplifier supply/return branches independently to the main supply region. Size traces, connectors and switch wiring for 3 A and the permitted voltage drop.
8. Keep the differential speaker pair short and twisted, preferably below 10 cm. Longer cables may require manufacturer-recommended output EMI filtering.
9. Place C55 at the ring connector and, for a long cable, bulk capacitance at the ring itself. Each LED must have local decoupling on the ring.
10. Verify actual footprint dimensions, connector mating parts, enclosure/button access and antenna clearances before ordering.

The TVS is **not** a sustained-overvoltage protector. Never connect 9 V or 12 V: the amplifier and LED ring are connected to the main 5 V rail. Start-up, brownout, audio noise, speaker temperature, USB operation and full-white/full-volume current require prototype testing.

## Library correction

The stock MAX98357A symbol describes exposed pad 17 as `unspecified`. The project's embedded symbol correctly marks that grounded pad as `power_in`; no system-wide KiCad library was changed. Updating U3 from the stock library may reintroduce that ERC warning.

U1 uses the project-local `SoundMachine:ESP32-S3-WROOM-1_NoViaInPad`, reproducibly derived by `prepare_footprints.py`. It retains the stock solder lands, paste windows, antenna keepout and model but removes the twelve exposed-pad plated holes. Ground vias are adjacent and tented instead. Do not replace it with the stock via-in-pad footprint without reviewing the assembly process.

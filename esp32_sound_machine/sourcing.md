# Sourcing notes

Use the **manufacturer + exact MPN** columns in `bom.csv` for ordering. Parts were selected from standard distributor families, with standard KiCad footprints. No custom IC, crystal circuit or DFPlayer module is required.

Supplier information was reviewed on **2026-11-22** using public catalog/search results. Stock is volatile and search data can lag; this is not a reserved stock quote. The MCP server's local JLC database was empty and DigiKey API credentials were not configured, so **automated live verification of every BOM line was not possible**.

## Key parts

| References | Exact part | Preferred route / reviewed listing |
|---|---|---|
| U1 | Espressif ESP32-S3-WROOM-1-N16R8 | [JLCPCB C2913202](https://jlcpcb.com/partdetail/C2913202), listed in stock. DigiKey's reviewed N16R8 listing showed no stock. |
| U2 | Diodes AP63203WU-7 | [JLCPCB C780769](https://jlcpcb.com/partdetail/DiodesIncorporated-AP63203WU7/C780769), listed in stock. DigiKey's reviewed listing showed no stock. |
| U3 | ADI MAX98357AETE+T | [DigiKey MAX98357AETE+TCT-ND](https://www.digikey.com/en/products/detail/analog-devices-inc-maxim-integrated/MAX98357AETE-T/4936122), listed in stock |
| U4 | TI SN74AHCT1G125DBVR | [DigiKey 296-4708-1-ND](https://www.digikey.com/en/products/detail/texas-instruments/SN74AHCT1G125DBVR/376028), listed in stock; LCSC C7484 |
| U5 | ST USBLC6-2SC6 | [DigiKey](https://www.digikey.com/en/products/detail/stmicroelectronics/USBLC6-2SC6/1040559); use ST, not an unreviewed same-name clone |
| Q1 | Diodes DMP3010LK3-13 | [DigiKey DMP3010LK3-13DICT-ND](https://www.digikey.com/en/products/detail/diodes-incorporated/DMP3010LK3-13/3076559), listed in stock; LCSC C154730. **TO-252, not SOT-23.** |
| F1 | Littelfuse 0451003.MRL | [DigiKey F2583CT-ND](https://www.digikey.com/en/products/detail/littelfuse-inc/0451003-MRL/700824), stocked listing; LCSC C13982. Nano² 451 footprint. |
| L1 | Bourns SRN6045TA-4R7M | [JLCPCB C2044594](https://jlcpcb.com/partdetail/BOURNS-SRN6045TA4R7M/C2044594), listed in stock. DigiKey's reviewed listing showed no stock. |
| J3 | GCT USB4105-GF-A | DigiKey catalog part; the footprint is specifically GCT USB4105, not a generic interchangeable USB-C connector |
| J7 | Hirose DM3AT-SF-PEJM5 | [DigiKey HR1964CT-ND](https://www.digikey.com/en/products/detail/hirose-electric-co-ltd/DM3AT-SF-PEJM5/2533565), stocked listing |
| SW2–SW7 | Omron B3F-1000 | Standard 6 mm through-hole tactile switch; recheck stock and actuator height |
| SW1, off-board | E-Switch PB400EEQR1BLK | DigiKey-listed DPST latching pushbutton, 3 A / 30 VDC. Use one pole, leave the other isolated. Check mechanical mounting. |
| J1/J2 | Phoenix Contact 1715721 | 2-position 5.08 mm terminal blocks |
| J5/J6 | JST S2B-XH-A(LF)(SN) / S3B-XH-A(LF)(SN) | Right-angle 2.50 mm XH headers, outward to the right; housing overhangs PCB. Buy matching housings and contacts/cables separately. Changed 2026-11-30; live stock not verified. |
| J4 | Samtec TSW-104-07-G-S-RA | Right-angle 1×4 2.54 mm service header facing left. Changed 2026-11-30; verify physical dimensions and live stock. |
| D1 | Littelfuse SMBJ5.0CA | Bidirectional SMB TVS; maintain exact voltage suffix and package |
| C2/C4/C5 | Murata GRM31CZ71C226ME15L | [DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/GRM31CZ71C226ME15L/13904808), listed in stock; 22 µF, 16 V, X7R, 1206 |
| C1/C32 | Panasonic EEE-FK1C101P | 100 µF, 16 V, 6.3 mm SMD electrolytic; check stock |
| C55 | Panasonic EEE-FK1A102P | [DigiKey PCE3772CT-ND](https://www.digikey.com/en/products/detail/panasonic-industry/EEE-FK1A102P/765942), listed in stock; 1000 µF, 10 V, 10 mm SMD |

## Passives and assembly

- Resistors use Yageo RC0603FR 1%, 0.1 W parts. The exact MPN is stored on every resistor. Same-value 0603 1% JLC basic parts are acceptable after verifying ratings; do not assign an LCSC code belonging to a different manufacturer while retaining the Yageo MPN.
- 100 nF: Murata GRM188R71C104KA01D, 0603, 16 V X7R.
- 1 µF: Murata GRM188R71A105KA61D, 0603, 10 V X7R.
- 10 nF: Murata GRM188R71H103KA01D, 0603, 50 V X7R.
- 10 µF: Murata GRM21BR61A106KE19L, 0805, 10 V X5R.
- Recheck current availability of passive MPNs before purchase. Replacements must preserve package, capacitance/tolerance, voltage, dielectric and effective capacitance under DC bias.
- JLC/LCSC IDs are included only where the exact part was identified. A blank LCSC field is **not** a JLC-ready line; source from DigiKey, use JLC global sourcing/consignment, or approve a matching stocked alternative.
- The BOM mixes SMT ICs/passives with through-hole buttons/connectors. Check JLC's assembly capabilities/tier and hand-fit THT parts if necessary.
- SW1 is included for purchasing but is explicitly **off-board** and has no PCB footprint.

## Approved architectural alternative, not an automatic substitution

[ESP32-S3-WROOM-1-N16R2 at DigiKey](https://www.digikey.com/en/products/detail/espressif-systems/ESP32-S3-WROOM-1-N16R2/16162644) was listed in stock and uses the same WROOM-1 footprint. It has 16 MB flash but **2 MB quad PSRAM**, rather than 8 MB octal PSRAM. It is adequate for this playback architecture, but the firmware PSRAM configuration must change. Do not silently substitute it in assembly.

## External items

Reuse the existing 4 Ω speaker and LED ring only after confirming their power rating, protocol and pixel count. Also obtain a regulated 5 V/3 A supply, microSD card, USB data cable, connector mating cables, and the off-board power-switch mounting/wiring. These accessories, apart from SW1, are not PCB BOM lines.

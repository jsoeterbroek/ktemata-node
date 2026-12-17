# Bill of materials

Prices are December 2026, before tax and shipping; ranges are estimates until the prototype is
quoted. This is a design BOM, not a purchase order.

## Node AI (default)

| Item | Qty | Unit | Notes |
|---|---:|---:|---|
| Raspberry Pi 5, 8 GB | 1 | $80 | 16 GB if the budget allows; the HAT has its own 8 GB |
| Raspberry Pi AI HAT+ 2 | 1 | $130 | Hailo-10H, 40 TOPS INT4, 8 GB; LLM/VLM support |
| Active Cooler | 1 | $5 | Required |
| AI HAT+ 2 heatsink | 1 | incl. | Supplied with the HAT |
| 40 mm 5 V fan | 1 | $5–10 | PWM or voltage-controlled |
| USB 3 NVMe enclosure | 1 | $15–25 | JMS583/RTL9210; avoid JMicron JMS561 |
| NVMe SSD, 1–2 TB | 1 | $80–160 | Endurance matters for index rebuilds |
| 27 W USB-C PSU | 1 | $12 | Official or equivalent 5 V/5 A |
| microSD, 16 GB | 1 | $8 | OS + recovery; card wear is acceptable with RO root |
| Printed case + fan mount | 1 | $8–15 | ~150–250 g PETG/ASA |
| Labels, box, QR | 1 | $5 | AP credentials, serial, pack profile |
| **Total** | | **$350–450** | before assembly, test and content |

## Node CPU

| Item | Qty | Unit | Notes |
|---|---:|---:|---|
| Raspberry Pi 5, 16 GB | 1 | $120 | More RAM for CPU inference |
| M.2 HAT+ | 1 | $12–20 | PCIe Gen 2/3 x1 |
| NVMe SSD, 1–2 TB | 1 | $80–160 | |
| Active Cooler + fan | 1 | $10–15 | |
| PSU, SD, case, labels | 1 | $30–40 | as above |
| **Total** | | **$260–360** | simpler, no accelerator |

## Not included

- Content licences and curation (the recurring cost).
- Assembly labour, test fixture, packaging, certification.
- A UPS or battery. The product is mains-only by design.
- A screen, keyboard or touchpad.

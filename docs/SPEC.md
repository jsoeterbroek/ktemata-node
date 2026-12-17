# Node specification

**Target: a headless, mains-powered knowledge appliance for one professional domain.** It is not
a laptop and not a general-purpose computer. The user reaches it from a browser over its own AP or
the local network.

## Configurations

| | Node AI | Node CPU |
|---|---|---|
| SBC | Raspberry Pi 5, 8 GB | Raspberry Pi 5, 16 GB |
| Accelerator | AI HAT+ 2 (Hailo-10H, 40 TOPS INT4, 8 GB) | none |
| Storage | USB 3 NVMe, 1–2 TB | M.2 HAT+ NVMe, 1–2 TB |
| Inference | 1–1.5 B LLM, embeddings; offloads CPU/RAM | 1–3 B quantised, CPU-bound |
| Idle / load (target) | 5–8 W / 12–15 W | 4–7 W / 10–13 W |
| BOM | § BOM.md | § BOM.md |

The AI HAT+ 2 and an M.2 HAT+ both use the Pi 5 PCIe port. Do not plan on both. Current LLM
throughput on the HAT is roughly CPU-level; its value is lower power, lower CPU load and freed Pi
RAM, not a faster token rate.

## Enclosure

- **Target:** 120 × 80 × 45 mm, printed PETG or ASA, < 500 g including the board stack.
- Lid with captive M3 screws; no tools for the reset/status access.
- Intake under the Pi, exhaust over the HAT; a 40 mm fan at 5 V or a 30 mm blower.
- Labels: pack profile, AP SSID/password, mDNS name, serial, manufacture date, safety text.
- No display, no keyboard. One status LED, one reset/factory button, one USB-C power inlet.
- Service access: HDMI and two USB-A ports remain reachable with the lid off (not cut into the
  shipping shell unless a recovery port is specified).

## Power

- 5 V / 5 A USB-C supply (27 W official). No battery, no UPS in this product.
- Load target: 5–8 W idle, 12–15 W during LLM inference; measure and publish both.
- **Power loss is expected.** Root filesystem read-only or overlayfs; pack/update writes go to a
  staging directory, are fsynced, then renamed; `kiwix.service` tolerates a missing/partial index.
- A 5 V supercap or small UPS is explicitly **not** included; the enclosure may leave room for a
  future 2-cell pack but the thermal budget does not assume one.

## Thermal

- Active Cooler on the Pi, heatsink on the AI HAT+ 2 (both supplied/standard).
- 40 mm fan, temperature curve; target SoC < 80 °C at 25 °C ambient under 30 min LLM load.
- The case is the heatsink of last resort; no sealed plastic box without an intake and exhaust.
- Acceptance: 30 min `hailo-ollama` query loop, no throttle below 1.5 GHz, HAT not above 85 °C.

## I/O and indicators

- 1 × USB-C power, 1 × Gigabit Ethernet, 2 × USB-A (one used by the NVMe bridge).
- Wi-Fi 2.4/5 GHz, AP + STA concurrently (AP for first boot/field use).
- 1 × status RGB LED: boot, AP, library ready, updating, error.
- 1 × reset: short press = reboot, 10 s = factory network reset, 20 s = factory reset.
- Optional: internal USB service port, external antenna cut-out.

## Software

- Raspberry Pi OS Lite 64-bit; read-only root after provisioning.
- `ktemata-kiwix`: kiwix-serve :8080, admin :8081, per-ZIM AI index.
- `ktemata-packs` manifest client: verify, install, activate, roll back.
- `avahi-daemon` for `ktemata-node.local`; NetworkManager for AP/STA.
- Watchdog, journald persistent logs in RAM, no telemetry.
- First boot creates an AP and a captive portal; no serial/keyboard needed.

## Updates

- Content packs: signed bundle, checksum-verified, installed next to the current version, then
  activated; previous version kept for rollback.
- Software: image-based A/B or a package update with a snapshot; no in-place partial upgrades.
- No UPS: an interrupted update must leave the previous pack and the previous root intact.

## Acceptance tests

1. Cold boot to AP + admin reachable in ≤ 60 s.
2. Admin loads on a phone; pack upload/install/rollback works with the network unplugged.
3. Idle and LLM load power within ±20 % of the targets; case < 45 °C surface.
4. 30 min LLM loop without thermal throttle; fan audible but not above 35 dBA at 1 m.
5. Pull power during a pack install; reboot; previous pack still serves.
6. Factory reset returns the device to AP/first-boot with the pack removed.
7. One-week soak: no leaked file descriptors, no full disk, library still answers.

## Non-goals

- No screen, keyboard, touchpad or battery.
- Not a general-purpose laptop; not a media centre.
- No cloud dependency for search or AI; no telemetry.
- Not medical or legal advice. The pack supplies references and disclaimers, not a practitioner.
- No claim of IP rating or drop resistance for the printed enclosure.

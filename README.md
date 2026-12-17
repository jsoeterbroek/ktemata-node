# ktemata-node

A headless Ktemata: a Raspberry Pi 5 with an AI HAT, a USB NVMe library and no screen, keyboard or
UPS. It serves a curated content pack — medical, law, science — over its own Wi-Fi/Ethernet to a
browser on any phone or laptop.

This repository owns the **device**: enclosure, BOM, image/provisioning, first-boot experience,
update client and pack installation. The library software is
[`ktemata-kiwix`](https://github.com/jsoeterbroek/ktemata-kiwix); the content format is
[`ktemata-packs`](https://github.com/jsoeterbroek/ktemata-packs).

**Status: design, not built.** Hardware has not been assembled or measured; the spec below is the
target. Do not treat the numbers as measured until the acceptance tests run.

## Two configurations

| | **Node AI** (default) | **Node CPU** |
|---|---|---|
| Compute | Pi 5, 8 GB | Pi 5, 16 GB |
| AI | AI HAT+ 2, 40 TOPS, 8 GB, 1–1.5 B models | small models on the CPU |
| Storage | 1–2 TB USB 3 NVMe | 1–2 TB NVMe on an M.2 HAT+ |
| Why | LLM offload, lower power, frees Pi RAM | no PCIe conflict, larger RAM, simpler |
| Note | AI HAT and M.2 HAT share the PCIe port; storage must be USB | no HAT; CPU inference is slower |

## Shape

```text
browser (phone/laptop)
        │  Wi-Fi AP or LAN
        ▼
  ktemata-kiwix :8080 library  ──  content pack (ktemata-packs)
                :8081 admin          ZIMs + AI indexes
        │
  ktemata-node: image, first boot, pack/update client
        │
  Pi 5 + AI HAT+ 2 + USB NVMe, in a printed case
```

## Tools

- `tools/packinstall.py` — verify a signed pack, install it, activate it, roll back. It delegates
  manifest/signature/artifact checks to the installed `ktemata-packs` tools.

```bash
python3 tools/packinstall.py verify bundle/ --trusted-keys /etc/ktemata/trusted-keys
python3 tools/packinstall.py install bundle/ --trusted-keys /etc/ktemata/trusted-keys
python3 tools/packinstall.py status
```

## Documents

- [`docs/SPEC.md`](docs/SPEC.md) — hardware, enclosure, power, thermal, I/O, acceptance tests.
- [`docs/BOM.md`](docs/BOM.md) — bill of materials and cost ranges.
- [`docs/FIRST-BOOT.md`](docs/FIRST-BOOT.md) — no-screen provisioning, AP, mDNS, reset, LED.
- [`docs/PACKS.md`](docs/PACKS.md) — install, verify, update and roll back content packs.
- [`docs/SPEC.md#non-goals`](docs/SPEC.md#non-goals) — what this device deliberately is not.

## Provisioning

The image is Raspberry Pi OS Lite 64-bit plus the ktemata-kiwix installer; first boot brings up the
AP, the captive portal and the admin. The sequence, credentials and reset behaviour are specified
in [`docs/FIRST-BOOT.md`](docs/FIRST-BOOT.md). No installer script is published until the first
prototype validates the flow.

## Licence

Software MIT; prose, drawings and the enclosure CC BY-SA 4.0. See [`LICENSE`](LICENSE) and
[`LICENSE-CONTENT`](LICENSE-CONTENT).

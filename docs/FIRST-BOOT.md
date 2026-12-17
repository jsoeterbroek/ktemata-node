# First boot (no screen, no keyboard)

The node ships with a flashed microSD and a label. There is no display and no keyboard; the first
boot must be reachable from a phone or laptop.

## Sequence

1. Insert the card, connect Ethernet (optional), connect 5 V USB-C.
2. The LED breathes blue while the image boots.
3. The node starts a Wi-Fi AP: SSID `Ktemata-Node-XXXX` (last four of the serial), WPA2 password on
   the label.
4. The LED turns solid green when the admin is up.
5. Join the AP, open <http://ktemata-node.local:8081/> (or the gateway address printed on the
   label, typically `10.42.0.1`). The captive portal opens the same page.
6. Sign in with the admin credentials on the label, then install the preloaded pack or upload one.
7. Optionally join the node to the site Wi-Fi from the admin; the AP can stay up for field use.

Ethernet, when present, is preferred for the admin and for updates. The AP is for first boot and
for places without a network.

## Network details

| Item | Value |
|---|---|
| AP SSID | `Ktemata-Node-XXXX` |
| AP password | 10 characters, unique per unit, on the label |
| AP subnet | `10.42.0.0/24`, node at `10.42.0.1` |
| mDNS | `ktemata-node.local` |
| Admin | `:8081`, Basic auth |
| Library | `:8080` |

The AP has no client isolation; anyone with the label password can read the library. The admin
password is separate and stronger. Change both on first login; the label is a bootstrap secret,
not a long-term one.

## Reset button

| Press | Action |
|---|---|
| < 1 s | reboot |
| 10 s | reset Wi-Fi (AP name/password back to the label, forget the site network) |
| 20 s | factory reset: network + admin credentials + remove installed packs; keep the OS |

The 20 s reset must be confirmed by the LED (three red flashes) before it acts.

## SD card and recovery

The OS card is read-only after provisioning. A recovery card with the same image and an empty pack
directory is the service path; there are no buttons to enter a bootloader. Keep the HDMI port
reachable with the lid off for console recovery, but do not cut a shipping hole for it.

## Security

- Unique AP and admin credentials per unit, stored on the label and in `/etc/ktemata/`.
- No default root password; SSH off unless enabled from the admin.
- Admin binds to the AP/LAN, never the public internet; no port forwarding instructions.
- Pack bundles are verified before install; unsigned bundles are refused once signing lands.
- No telemetry. Logs stay on the device.

## Acceptance

Cold boot to AP + admin in ≤ 60 s; the captive portal opens on iOS and Android; mDNS resolves on
Windows/macOS/Linux; the reset button performs the three documented actions.

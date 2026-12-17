# Content packs on the node

The node consumes bundles defined by [`ktemata-packs`](https://github.com/jsoeterbroek/ktemata-packs).
A bundle is a manifest plus ZIMs and AI indexes. The manifest is verified before anything is
installed.

## Layout

```text
/srv/kiwix/zim/                         active ZIMs (flat, pack-prefixed filenames)
/var/lib/ktemata/packs/<id>/<version>/  indexes + manifest copy
/var/lib/ktemata/packs/state.json       installed id/version, hashes, status
/var/lib/ktemata/staging/               upload/install scratch, cleared on boot
```

The admin lists the active pack, its version, source date, reviewer and disclaimer. A node refuses
a `draft` pack, a pack whose `min_node` is newer than the running node, and a bundle whose artifact
size or SHA-256 does not match.

## Install

1. Upload a bundle to the admin, or insert a USB stick; the node copies it to `staging/`.
2. Validate `manifest.json` (schema + semantic rules) and every artifact hash.
3. Check free space (`requirements.disk_gb` plus 10 %).
4. Install indexes into the versioned pack directory; copy ZIMs into `/srv/kiwix/zim` under the
   pack id prefix.
5. Write `state.json` with `status: activating`.
6. Rebuild `library.xml` and restart `kiwix.service`; wait for :8080.
7. Mark `active`; keep the previous pack version for rollback.

A failed step rolls back to the previous state. The ZIMs of the previous pack are kept until the
new pack is active and the next update succeeds.

## Update and rollback

- A new version is installed alongside the old one; activation is a state change plus a library
  rebuild.
- `Rollback` restores the previous manifest/state and removes the new ZIMs, then rebuilds.
- **No UPS:** install files are written to staging, fsynced, and only then renamed into place. Pull
  power at any point and the previous pack still serves.
- A pack with `status: released` is immutable. Never reuse id+version.

## Signing

The release key is offline and Ed25519; the node ships trusted public keys and records the key id.
Until signing is implemented, treat the transport as trusted LAN/USB and say so in the admin.
An unsigned bundle must not be labelled verified.

## Customer content

Customer documents go into a separate `custom` pack, never mixed into a released domain pack. They
stay on the device; the node never uploads them. The customer owns the rights and the backup.

## API

The node exposes `GET /api/pack` for the active pack and `POST /api/pack/install` /
`POST /api/pack/rollback` on the admin. The manifest and node API are versioned independently;
`min_node` is enforced at install time.

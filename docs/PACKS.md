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

Packs are signed with an offline Ed25519 key and a detached `manifest.json.sig` over canonical JSON.
The node ships public keys in `/etc/ktemata/trusted-keys/<key_id>.pem`; it records the key id, verifies
the signature and every artifact hash before copying anything. A missing/unknown key or a modified
manifest is refused. `ktemata-packs/tools/packsign.py` creates and verifies keys.

The client runs:

```bash
packinstall.py verify  bundle/ --trusted-keys /etc/ktemata/trusted-keys
packinstall.py install bundle/ --trusted-keys /etc/ktemata/trusted-keys
packinstall.py rollback
packinstall.py status
```

`--pack-tools` points at the installed `ktemata-packs` tools (default
`/usr/local/lib/ktemata-packs`). `--no-restart` is for tests; `--dry-run` prints the plan.

## Customer content
## Customer content

Customer documents go into a separate `custom` pack, never mixed into a released domain pack. They
stay on the device; the node never uploads them. The customer owns the rights and the backup.

## API

The node exposes `GET /api/pack` for the active pack and `POST /api/pack/install` /
`POST /api/pack/rollback` on the admin. The manifest and node API are versioned independently;
`min_node` is enforced at install time.

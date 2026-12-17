"""Tests for the node pack installer (uses the sibling ktemata-packs tools)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS = Path(os.environ.get("KTEMATA_PACKS_TOOLS", ROOT.parent / "ktemata-packs" / "tools"))


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


packsign = load("packsign", PACKS / "packsign.py")
packinstall = load("packinstall", ROOT / "tools" / "packinstall.py")


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.zim = self.root / "zim"
        self.state = self.root / "state"
        self.library = self.root / "library.xml"
        self.keys = self.root / "keys"
        self.keys.mkdir()
        self.key = self.root / "release.pem"
        self.pub, self.kid = packsign.keygen(self.key)
        (self.keys / f"{self.kid}.pem").write_bytes(self.pub.read_bytes())

    def bundle(self, version: str, payload: bytes = b"zim data") -> Path:
        bundle = self.root / f"bundle-{version}"
        (bundle / "artifacts").mkdir(parents=True)
        zim = bundle / "artifacts" / "one.zim"
        idx = bundle / "artifacts" / "one.idx"
        zim.write_bytes(payload)
        idx.write_bytes(b"index data")
        artifacts = []
        for path in (zim, idx):
            artifacts.append({
                "path": path.relative_to(bundle).as_posix(),
                "kind": "zim" if path.suffix == ".zim" else "index",
                "size": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            })
        data = {
            "schema_version": 1,
            "id": "demo-pack",
            "version": version,
            "profile": "science",
            "language": "en",
            "jurisdiction": None,
            "title": "Demo pack",
            "description": "A pack for the installer tests.",
            "status": "released",
            "reviewed_by": "Reviewer",
            "sources": [{"name": "x", "url": "https://example.org/",
                         "licence": "CC BY 4.0", "retrieved": "2026-12-17"}],
            "artifacts": artifacts,
            "requirements": {"min_node": "0.1", "min_kiwix": "3.7", "disk_gb": 1},
            "created": "2026-12-17",
            "updated": "2026-12-17",
        }
        manifest = bundle / "manifest.json"
        manifest.write_text(json.dumps(data))
        packsign.sign(manifest, self.key)
        return bundle

    def install(self, bundle, node="0.1.0", restart=False, dry=False):
        packinstall.install(bundle, self.keys, PACKS, self.zim, self.state, self.library,
                            node, restart, dry)

    def test_install_activate_rollback(self):
        self.install(self.bundle("2026.12"))
        state = packinstall.load_state(self.state)
        self.assertEqual(state["active"]["version"], "2026.12")
        self.assertTrue((self.zim / "demo-pack-2026.12-one.zim").is_file())
        self.assertTrue((self.state / "packs/demo-pack/2026.12/artifacts/one.idx").is_file())

        self.install(self.bundle("2026.12.1", b"second zim"))
        state = packinstall.load_state(self.state)
        self.assertEqual(state["active"]["version"], "2026.12.1")
        self.assertEqual(state["previous"]["version"], "2026.12")
        self.assertTrue((self.zim / "demo-pack-2026.12.1-one.zim").is_file())

        packinstall.rollback(self.zim, self.state, self.library, restart=False, dry=False)
        state = packinstall.load_state(self.state)
        self.assertEqual(state["active"]["version"], "2026.12")
        self.assertIsNone(state["previous"])
        self.assertFalse((self.zim / "demo-pack-2026.12.1-one.zim").exists())
        self.assertTrue((self.zim / "demo-pack-2026.12-one.zim").is_file())

    def test_tampered_artifact_is_refused(self):
        bundle = self.bundle("2026.12")
        (bundle / "artifacts/one.zim").write_bytes(b"tampered")
        with self.assertRaises(packinstall.InstallError):
            self.install(bundle)
        self.assertFalse((self.zim / "demo-pack-2026.12-one.zim").exists())

    def test_untrusted_key_is_refused(self):
        for path in self.keys.iterdir():
            path.unlink()
        with self.assertRaises(packinstall.InstallError):
            self.install(self.bundle("2026.12"))

    def test_newer_node_requirement_is_refused(self):
        bundle = self.bundle("2026.12")
        manifest = json.loads((bundle / "manifest.json").read_text())
        manifest["requirements"]["min_node"] = "9.0"
        (bundle / "manifest.json").write_text(json.dumps(manifest))
        packsign.sign(bundle / "manifest.json", self.key)
        with self.assertRaises(packinstall.InstallError):
            self.install(bundle, node="0.1.0")

    def test_dry_run_changes_nothing(self):
        self.install(self.bundle("2026.12"), dry=True)
        self.assertFalse(self.state.exists())
        self.assertFalse(self.zim.exists())

    def test_cli_verify_install_status(self):
        bundle = self.bundle("2026.12")
        base = ["--pack-tools", str(PACKS)]
        self.assertEqual(packinstall.main(base + ["verify", str(bundle),
                                                  "--trusted-keys", str(self.keys)]), 0)
        self.assertEqual(packinstall.main(base + [
            "install", str(bundle), "--trusted-keys", str(self.keys),
            "--zim-dir", str(self.zim), "--state-dir", str(self.state),
            "--library-xml", str(self.library), "--no-restart",
        ]), 0)
        self.assertEqual(packinstall.main(base + ["status", "--state-dir", str(self.state)]), 0)


if __name__ == "__main__":
    unittest.main()

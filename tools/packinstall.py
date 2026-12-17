#!/usr/bin/env python3
"""Install and roll back Ktemata content packs on a node.

The manifest format, validator and signer live in ktemata-packs. The node image installs those
tools under /usr/local/lib/ktemata-packs; point --pack-tools at them otherwise.

  packinstall.py verify  bundle/ --trusted-keys /etc/ktemata/trusted-keys
  packinstall.py install bundle/ --trusted-keys /etc/ktemata/trusted-keys
  packinstall.py rollback
  packinstall.py status

Packs are verified (schema, signature, artifact hashes) before anything is copied. ZIMs go to the
Kiwix library, indexes to a versioned pack directory, and state.json changes only after a
successful activation. The previous pack survives a failed install or a power cut.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ZIM_DIR = Path("/srv/kiwix/zim")
STATE_DIR = Path("/var/lib/ktemata/packs")
LIBRARY_XML = Path("/var/lib/kiwix/library.xml")
PACK_TOOLS = Path(os.environ.get("KTEMATA_PACK_TOOLS", "/usr/local/lib/ktemata-packs"))
NODE_VERSION = "0.1.0"


class InstallError(Exception):
    pass


def run_tool(tool: Path, *args: str) -> None:
    result = subprocess.run([sys.executable, str(tool), *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise InstallError(result.stderr.strip() or f"{tool.name} failed")


def verify_bundle(bundle: Path, trusted: Path, tools: Path) -> dict:
    manifest = bundle / "manifest.json"
    if not manifest.is_file():
        raise InstallError(f"no manifest.json in {bundle}")
    if not trusted.is_dir():
        raise InstallError(f"trusted keys directory not found: {trusted}")
    run_tool(tools / "packctl.py", "validate", str(manifest))
    run_tool(tools / "packsign.py", "verify", str(manifest), "--trusted-keys", str(trusted))
    run_tool(tools / "packctl.py", "verify", str(manifest), "--root", str(bundle))
    return json.loads(manifest.read_text())


def version_tuple(text: str) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError as exc:
        raise InstallError(f"bad version: {text}") from exc


def load_state(state_dir: Path) -> dict:
    path = state_dir / "state.json"
    if not path.is_file():
        return {"active": None, "previous": None}
    return json.loads(path.read_text())


def save_state(state_dir: Path, state: dict) -> None:
    state_dir.mkdir(parents=True, exist_ok=True)
    tmp = state_dir / "state.json.tmp"
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True))
    os.replace(tmp, state_dir / "state.json")


def remove_files(entry: dict | None, zim_dir: Path, state_dir: Path) -> None:
    if not entry:
        return
    for rel in entry.get("files", []):
        path = state_dir / "packs" / rel
        try:
            path.unlink()
        except FileNotFoundError:
            pass
    for rel in entry.get("zims", []):
        path = zim_dir / rel
        try:
            path.unlink()
        except FileNotFoundError:
            pass
    directory = state_dir / "packs" / entry["id"] / entry["version"]
    shutil.rmtree(directory, ignore_errors=True)


def activate(zim_dir: Path, library_xml: Path, restart: bool, dry: bool) -> None:
    if not restart:
        return
    if dry:
        print(f"[dry-run] kiwix-library {zim_dir} {library_xml}")
        print("[dry-run] systemctl restart kiwix.service")
        return
    try:
        subprocess.run(["kiwix-library", str(zim_dir), str(library_xml)], check=True,
                       capture_output=True)
        subprocess.run(["systemctl", "restart", "kiwix.service"], check=True,
                       capture_output=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise InstallError(f"activation failed: {exc}") from exc


def install(bundle: Path, trusted: Path, tools: Path, zim_dir: Path, state_dir: Path,
            library_xml: Path, node_version: str, restart: bool, dry: bool) -> None:
    data = verify_bundle(bundle, trusted, tools)
    if version_tuple(data["requirements"]["min_node"]) > version_tuple(node_version):
        raise InstallError(f"pack needs node {data['requirements']['min_node']}, this is {node_version}")
    if data["status"] == "draft":
        raise InstallError("refusing a draft pack")

    total = sum(int(art["size"]) for art in data["artifacts"])
    needed = total + max(0, data["requirements"]["disk_gb"] * 1_000_000_000 - total)
    needed = int(needed * 1.1)
    free = shutil.disk_usage(state_dir if state_dir.exists() else state_dir.parent).free
    if free < needed:
        raise InstallError(f"need {needed // 1_000_000} MB free, have {free // 1_000_000} MB")

    state = load_state(state_dir)
    version = data["version"]
    stage = state_dir / "packs" / data["id"] / version
    files: list[str] = []
    zims: list[str] = []
    old_previous = state.get("previous")
    committed = False

    if dry:
        print(f"[dry-run] install {data['id']} {version}: {len(data['artifacts'])} artifacts")
        for art in data["artifacts"]:
            print(f"  {art['kind']:6s} {art['path']} -> "
                  f"{'(zim)' if art['kind'] == 'zim' else stage / art['path']}")
        return

    if stage.exists():
        raise InstallError(f"{stage} already exists")
    stage.mkdir(parents=True)
    zim_dir.mkdir(parents=True, exist_ok=True)
    new = {"id": data["id"], "version": version, "dir": str(stage),
           "files": [], "zims": []}
    try:
        for art in data["artifacts"]:
            src = bundle / art["path"]
            if art["kind"] == "zim":
                name = f"{data['id']}-{version}-{Path(art['path']).name}"
                dst = zim_dir / name
                zims.append(name)
            else:
                dst = stage / art["path"]
                files.append(dst.relative_to(state_dir / "packs").as_posix())
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        new["files"], new["zims"] = files, zims
        previous = state.get("active")
        state = {"active": new, "previous": previous,
                 "manifest_sha256": hashlib.sha256((bundle / "manifest.json").read_bytes()).hexdigest()}
        save_state(state_dir, state)
        committed = True
        try:
            activate(zim_dir, library_xml, restart, dry)
        except InstallError:
            remove_files(new, zim_dir, state_dir)
            save_state(state_dir, {"active": previous, "previous": old_previous})
            raise
        # Drop the pack replaced two installs ago; keep the immediate previous for rollback.
        if old_previous:
            remove_files(old_previous, zim_dir, state_dir)
        print(f"installed {data['id']} {version} ({len(zims)} ZIMs, {len(files)} files)")
    except Exception:
        if not committed:
            shutil.rmtree(stage, ignore_errors=True)
        raise


def rollback(zim_dir: Path, state_dir: Path, library_xml: Path, restart: bool, dry: bool) -> None:
    state = load_state(state_dir)
    active, previous = state.get("active"), state.get("previous")
    if not active:
        raise InstallError("no active pack")
    if not previous:
        raise InstallError("no previous pack to roll back to")
    if dry:
        print(f"[dry-run] remove {active['id']} {active['version']}, restore "
              f"{previous['id']} {previous['version']}")
        return
    remove_files(active, zim_dir, state_dir)
    state = {"active": previous, "previous": None}
    save_state(state_dir, state)
    activate(zim_dir, library_xml, restart, dry)
    print(f"rolled back to {previous['id']} {previous['version']}")


def status(state_dir: Path) -> None:
    state = load_state(state_dir)
    for label in ("active", "previous"):
        entry = state.get(label)
        print(f"{label:8s} " + (f"{entry['id']} {entry['version']}" if entry else "-"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pack-tools", type=Path, default=PACK_TOOLS)
    sub = parser.add_subparsers(dest="command", required=True)

    p_verify = sub.add_parser("verify")
    p_verify.add_argument("bundle", type=Path)
    p_verify.add_argument("--trusted-keys", type=Path, required=True)

    p_install = sub.add_parser("install")
    p_install.add_argument("bundle", type=Path)
    p_install.add_argument("--trusted-keys", type=Path, required=True)
    p_install.add_argument("--zim-dir", type=Path, default=ZIM_DIR)
    p_install.add_argument("--state-dir", type=Path, default=STATE_DIR)
    p_install.add_argument("--library-xml", type=Path, default=LIBRARY_XML)
    p_install.add_argument("--node-version", default=NODE_VERSION)
    p_install.add_argument("--no-restart", action="store_true")
    p_install.add_argument("--dry-run", action="store_true")

    p_rollback = sub.add_parser("rollback")
    p_rollback.add_argument("--zim-dir", type=Path, default=ZIM_DIR)
    p_rollback.add_argument("--state-dir", type=Path, default=STATE_DIR)
    p_rollback.add_argument("--library-xml", type=Path, default=LIBRARY_XML)
    p_rollback.add_argument("--no-restart", action="store_true")
    p_rollback.add_argument("--dry-run", action="store_true")

    p_status = sub.add_parser("status")
    p_status.add_argument("--state-dir", type=Path, default=STATE_DIR)

    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            data = verify_bundle(args.bundle, args.trusted_keys, args.pack_tools)
            print(f"{data['id']} {data['version']}: verified")
        elif args.command == "install":
            install(args.bundle, args.trusted_keys, args.pack_tools, args.zim_dir,
                    args.state_dir, args.library_xml, args.node_version,
                    not args.no_restart, args.dry_run)
        elif args.command == "rollback":
            rollback(args.zim_dir, args.state_dir, args.library_xml,
                     not args.no_restart, args.dry_run)
        elif args.command == "status":
            status(args.state_dir)
    except (InstallError, OSError, json.JSONDecodeError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

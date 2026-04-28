#!/usr/bin/env python3
"""scripts/blind_audit_seal.py — phase 5 / phase 8 (un)seal mapping.

Phase 5 (blind):
    * pseudo-anonymises both groups into ./blind-pool/svc-A1 .. svc-A20
    * writes mapping {svc-Aj: {orig_svc, group}} to mapping.json
    * encrypts mapping.json with AES-256-GCM and writes mapping.enc
    * deletes the plaintext mapping.json from the working tree

Phase 8 (unseal):
    * decrypts mapping.enc back to mapping.json using the custodian's key

The AES key is read from a file (--aes-key-file) — the file MUST be
provided by an independent custodian and MUST NOT be checked into git.
"""
from __future__ import annotations
import argparse, json, os, pathlib, random, secrets, shutil, sys


def load_key(path: pathlib.Path) -> bytes:
    raw = path.read_bytes().strip()
    # Accept either 32 raw bytes or 64-char hex
    if len(raw) == 32:
        return raw
    try:
        b = bytes.fromhex(raw.decode())
        if len(b) == 32:
            return b
    except Exception:
        pass
    sys.exit("aes-key-file must contain 32 raw bytes or 64 hex chars")


def encrypt(key: bytes, plaintext: bytes) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = secrets.token_bytes(12)
    ct = AESGCM(key).encrypt(nonce, plaintext, None)
    return b"SESDDv1" + nonce + ct


def decrypt(key: bytes, blob: bytes) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if not blob.startswith(b"SESDDv1"):
        sys.exit("not a SESDDv1 sealed blob")
    nonce, ct = blob[7:19], blob[19:]
    return AESGCM(key).decrypt(nonce, ct, None)


def cmd_seal(args) -> int:
    rng = random.Random(args.seed)
    services: list[tuple[str, pathlib.Path]] = []
    for grp_dir, grp in [(args.shuffle[0], "A"), (args.shuffle[1], "B")]:
        for svc in sorted(pathlib.Path(grp_dir).glob("svc-*")):
            services.append((grp, svc))
    rng.shuffle(services)
    if not services:
        sys.exit("no services found under --shuffle dirs")

    target = pathlib.Path(args.target)
    target.mkdir(parents=True, exist_ok=True)
    mapping = {}
    for j, (grp, src) in enumerate(services, 1):
        anon = f"svc-A{j}"
        dst = target / anon
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        mapping[anon] = {"orig_svc": src.name, "group": grp}

    mapping_json = json.dumps(mapping, indent=2, sort_keys=True).encode()
    key = load_key(pathlib.Path(args.aes_key_file))
    pathlib.Path(args.mapping_out).write_bytes(encrypt(key, mapping_json))
    # purge plaintext if any earlier exists
    plain = pathlib.Path("mapping.json")
    if plain.exists(): plain.unlink()
    print(f"sealed {len(mapping)} services → {args.mapping_out}")
    return 0


def cmd_unseal(args) -> int:
    key = load_key(pathlib.Path(args.aes_key_file))
    blob = pathlib.Path(args.mapping).read_bytes()
    out = pathlib.Path(args.out)
    out.write_bytes(decrypt(key, blob))
    out.chmod(0o600)
    print(f"unsealed → {out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--decrypt", action="store_true",
                    help="phase 8: unseal mapping.enc → mapping.json")
    ap.add_argument("--shuffle", nargs=2, metavar=("GROUP_A_DIR", "GROUP_B_DIR"),
                    help="phase 5: directories to shuffle into anon pool")
    ap.add_argument("--target", default="blind-pool",
                    help="phase 5: anon pool target dir")
    ap.add_argument("--mapping-out", default="mapping.enc",
                    help="phase 5: where to write encrypted mapping")
    ap.add_argument("--mapping", default="mapping.enc",
                    help="phase 8: encrypted blob to decrypt")
    ap.add_argument("--out", default="mapping.json",
                    help="phase 8: where to write decrypted mapping")
    ap.add_argument("--aes-key-file", required=True)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    return cmd_unseal(args) if args.decrypt else cmd_seal(args)


if __name__ == "__main__":
    sys.exit(main())

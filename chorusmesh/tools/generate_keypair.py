"""
Generate the RSA-2048 keypair used to sign/verify license keys.

Run ONCE when setting up ChorusMesh for the first time:

    python -m chorusmesh.tools.generate_keypair

Output:
  chorusmesh_private.pem  — keep SECRET, never commit, use to sign keys
  chorusmesh_public.pem   — paste into chorusmesh/license.py _PUBLIC_KEY_PEM

IMPORTANT: Store chorusmesh_private.pem in a password manager or secrets
vault (e.g. 1Password, AWS Secrets Manager). Losing it means you cannot
issue new license keys. Leaking it means anyone can forge keys.
"""

from __future__ import annotations

import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate() -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key  = private_key.public_key()

    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    priv_path = Path("chorusmesh_private.pem")
    pub_path  = Path("chorusmesh_public.pem")

    priv_path.write_bytes(priv_pem)
    pub_path.write_bytes(pub_pem)
    priv_path.chmod(0o600)   # owner read-only

    print("=" * 60)
    print("RSA-2048 keypair generated.")
    print()
    print(f"  Private key: {priv_path.resolve()}")
    print(f"  Public key:  {pub_path.resolve()}")
    print()
    print("NEXT STEPS:")
    print("  1. Move chorusmesh_private.pem to a secure location")
    print("     (password manager / AWS Secrets Manager / 1Password)")
    print()
    print("  2. Open chorusmesh/license.py and replace _PUBLIC_KEY_PEM")
    print("     with the contents of chorusmesh_public.pem:")
    print()
    print(pub_pem.decode())
    print("  3. Add chorusmesh_private.pem to .gitignore")
    print("  4. NEVER commit the private key to git")
    print("=" * 60)


if __name__ == "__main__":
    generate()

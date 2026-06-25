"""
Generate a ChorusMesh license key (JWT signed with your private key).

Usage (CLI — registered as `chorusmesh-keygen` entry point):

    chorusmesh-keygen \\
        --private-key /path/to/chorusmesh_private.pem \\
        --tier team \\
        --company "Acme Corp" \\
        --nodes 10 \\
        --days 365

    # Override specific features beyond what the tier includes:
    chorusmesh-keygen --tier developer --company "Startup Inc" \\
        --extra-features slack,custom_rules --days 30

Output: prints the JWT to stdout (pipe to pbcopy / clip / email).

Example:
    chorusmesh-keygen --tier team --company "Acme Corp" | pbcopy
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.serialization import load_pem_private_key

# Feature sets per tier (must match license.py)
_TIER_FEATURES: dict[str, list[str]] = {
    "developer": [],
    "team": [
        "slack", "pagerduty", "custom_rules",
        "alert_history_7d", "multi_recipients", "kafka", "nats", "raft",
        "per_tenant_budgets",
    ],
    "business": [
        "slack", "pagerduty", "opsgenie", "custom_webhooks", "custom_rules",
        "escalation_chains", "alert_history_7d", "alert_history_30d",
        "multi_recipients", "kafka", "nats", "raft", "multi_region",
        "geo_routing", "per_tenant_budgets", "cost_dashboards",
    ],
    "enterprise": [
        "slack", "pagerduty", "opsgenie", "custom_webhooks", "custom_rules",
        "escalation_chains", "alert_history_7d", "alert_history_30d",
        "multi_recipients", "kafka", "nats", "raft", "multi_region",
        "geo_routing", "per_tenant_budgets", "cost_dashboards",
        "chargeback_reports", "air_gap", "soc2_docs", "dedicated_support",
    ],
}

_TIER_NODES: dict[str, int] = {
    "developer": 3,
    "team":      10,
    "business":  50,
    "enterprise": -1,
}


def generate_key(
    private_key_path: str,
    tier: str,
    company: str,
    days: int,
    nodes: int | None = None,
    extra_features: list[str] | None = None,
) -> str:
    pem = Path(private_key_path).read_bytes()
    private_key = load_pem_private_key(pem, password=None)

    features = list(_TIER_FEATURES.get(tier, []))
    if extra_features:
        features = list(set(features + extra_features))

    node_limit = nodes if nodes is not None else _TIER_NODES.get(tier, 3)

    now = int(time.time())
    payload = {
        "tier":      tier,
        "nodes":     node_limit,
        "features":  features,
        "issued_to": company,
        "iat":       now,
        "exp":       now + days * 86400,
    }

    token = jwt.encode(payload, private_key, algorithm="RS256")  # type: ignore[arg-type]
    return token


def cli() -> None:
    parser = argparse.ArgumentParser(description="Generate a ChorusMesh license key")
    parser.add_argument("--private-key", required=True,
                        help="Path to chorusmesh_private.pem")
    parser.add_argument("--tier", required=True,
                        choices=["developer", "team", "business", "enterprise"])
    parser.add_argument("--company", required=True, help="Company / customer name")
    parser.add_argument("--days", type=int, default=365,
                        help="Validity period in days (default: 365)")
    parser.add_argument("--nodes", type=int, default=None,
                        help="Override node limit (default: tier default)")
    parser.add_argument("--extra-features", default="",
                        help="Comma-separated extra feature flags to grant")
    args = parser.parse_args()

    extra = [f.strip() for f in args.extra_features.split(",") if f.strip()]

    try:
        token = generate_key(
            private_key_path = args.private_key,
            tier             = args.tier,
            company          = args.company,
            days             = args.days,
            nodes            = args.nodes,
            extra_features   = extra or None,
        )
    except FileNotFoundError:
        print(f"ERROR: Private key not found: {args.private_key}", file=sys.stderr)
        print("Run: python -m chorusmesh.tools.generate_keypair", file=sys.stderr)
        sys.exit(1)

    print(token)

    # Also print a human-readable summary to stderr so it doesn't mix with the key
    import json
    import base64
    # Decode payload without verification for display
    parts   = token.split(".")
    padded  = parts[1] + "=" * (-len(parts[1]) % 4)
    decoded = json.loads(base64.urlsafe_b64decode(padded))

    import datetime
    exp_dt = datetime.datetime.fromtimestamp(decoded["exp"])

    print("\n--- License Summary (stderr) ---", file=sys.stderr)
    print(f"  Company  : {decoded['issued_to']}", file=sys.stderr)
    print(f"  Tier     : {decoded['tier']}", file=sys.stderr)
    print(f"  Nodes    : {decoded['nodes']} (-1 = unlimited)", file=sys.stderr)
    print(f"  Expires  : {exp_dt.strftime('%Y-%m-%d')} ({args.days} days)", file=sys.stderr)
    print(f"  Features : {', '.join(decoded['features']) or 'none'}", file=sys.stderr)
    print("--------------------------------", file=sys.stderr)
    print("Set on the customer's server:", file=sys.stderr)
    print(f"  export CHORUSMESH_LICENSE_KEY={token}", file=sys.stderr)


if __name__ == "__main__":
    cli()

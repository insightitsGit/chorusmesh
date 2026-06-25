"""
chorusmesh.license
==================
JWT-based offline license enforcement.

The license key is a JWT signed with InsightIts' RSA-2048 private key.
The matching public key is bundled in this file — no phone-home, no internet.

Environment variable: CHORUSMESH_LICENSE_KEY

JWT claims:
  tier        — "developer" | "team" | "business" | "enterprise"
  nodes       — int, max registered nodes (-1 = unlimited)
  features    — list[str], feature flags unlocked for this key
  issued_to   — str, company / person name (for display only)
  iat         — issued-at timestamp
  exp         — expiry timestamp

Feature flag strings (checked via `license.has("slack")` etc.):
  slack, pagerduty, opsgenie, custom_webhooks
  custom_rules, escalation_chains, alert_history_7d, alert_history_30d
  multi_recipients, kafka, nats, raft, multi_region, geo_routing
  per_tenant_budgets, cost_dashboards, chargeback_reports
  air_gap, soc2_docs, dedicated_support
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional

import jwt
from cryptography.hazmat.primitives.serialization import load_pem_public_key

# ---------------------------------------------------------------------------
# Bundled public key — REPLACE with your real public key after running
# tools/generate_keypair.py
# ---------------------------------------------------------------------------
_PUBLIC_KEY_PEM = b"""-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAtbJlwedHT4F1sO9Ugm9I
qmNfcB/sKsAWyzkecQTrulStbhZ5hYTmYTcq+uEqWsp+BNH6nSlzdmaS7g6lJbTw
cu3JJRjkdUpX4jWBpJzkZx85CTCcTWwZYtkGuvAir6tiSdAmiEheSQVEFYYe+sR7
/YgXjH7W579tCDb44Bwba1G6LHgsuEraOQhObm/gasBFKMWhKhzJgcAo4yGefewS
I9zvjWyjaD0VU5lOcZV3N3gjc9yNdj9vY2AEKsJGPp2BZd0o7u/LNTQNn1L6lMO+
YjeTtp4RLhPFk86LupLrds703kM6R1q0HLfILweQXOSSBtTW+EJyidW+oAiokwhX
FwIDAQAB
-----END PUBLIC KEY-----
"""

# ---------------------------------------------------------------------------
# Tier definitions — what each tier implies by default
# (individual keys may grant additional features via the features claim)
# ---------------------------------------------------------------------------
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

_TIER_NODE_LIMITS: dict[str, int] = {
    "developer": 3,
    "team":      10,
    "business":  50,
    "enterprise": -1,  # unlimited
}

# Trial window for no-key mode
_TRIAL_DAYS = 30


@dataclass
class LicenseInfo:
    tier:       str
    nodes:      int          # -1 = unlimited
    features:   list[str]
    issued_to:  str
    expires_at: Optional[float]   # None = never (enterprise custom)
    trial:      bool = False
    valid:      bool = True
    message:    str  = ""

    def has(self, feature: str) -> bool:
        return feature in self.features

    def check_node_limit(self, current_nodes: int) -> bool:
        if self.nodes == -1:
            return True
        return current_nodes <= self.nodes

    @property
    def days_remaining(self) -> Optional[int]:
        if self.expires_at is None:
            return None
        remaining = self.expires_at - time.time()
        return max(0, int(remaining / 86400))

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return time.time() > self.expires_at


def _trial_license() -> LicenseInfo:
    """30-day Developer trial — activated when no key is set."""
    # Use a file to track trial start so it persists across restarts
    trial_file = os.path.expanduser("~/.chorusmesh_trial")
    if os.path.exists(trial_file):
        with open(trial_file) as f:
            start = float(f.read().strip())
    else:
        start = time.time()
        with open(trial_file, "w") as f:
            f.write(str(start))

    expires_at = start + _TRIAL_DAYS * 86400
    valid      = time.time() < expires_at
    days_left  = max(0, int((expires_at - time.time()) / 86400))

    return LicenseInfo(
        tier      = "developer",
        nodes     = 3,
        features  = [],
        issued_to = "Trial",
        expires_at= expires_at,
        trial     = True,
        valid     = valid,
        message   = (
            f"ChorusMesh Developer trial — {days_left} days remaining. "
            f"Upgrade at https://github.com/insightitsGit/chorusmesh"
        ) if valid else (
            "ChorusMesh trial expired. Set CHORUSMESH_LICENSE_KEY to continue. "
            "Contact insightits.info@gmail.com"
        ),
    )


@lru_cache(maxsize=1)
def load_license() -> LicenseInfo:
    """
    Load and verify the license. Called once at import time; cached forever.
    Call `load_license.cache_clear()` in tests to reset.
    """
    key_str = os.getenv("CHORUSMESH_LICENSE_KEY", "").strip()
    if not key_str:
        return _trial_license()

    # Check if public key is still the placeholder
    if b"REPLACE_WITH_YOUR" in _PUBLIC_KEY_PEM:
        return LicenseInfo(
            tier="developer", nodes=3, features=[], issued_to="Dev Build",
            expires_at=None, trial=False, valid=True,
            message="WARNING: Public key not configured. Run tools/generate_keypair.py first.",
        )

    try:
        public_key = load_pem_public_key(_PUBLIC_KEY_PEM)
        payload    = jwt.decode(
            key_str,
            public_key,                    # type: ignore[arg-type]
            algorithms=["RS256"],
            options={"verify_exp": True},
        )
    except jwt.ExpiredSignatureError:
        # Expired: keep running, block new node registrations
        try:
            payload = jwt.decode(
                key_str, public_key,       # type: ignore[arg-type]
                algorithms=["RS256"],
                options={"verify_exp": False},
            )
            return LicenseInfo(
                tier      = payload.get("tier", "developer"),
                nodes     = payload.get("nodes", 3),
                features  = payload.get("features", []),
                issued_to = payload.get("issued_to", "Unknown"),
                expires_at= payload.get("exp"),
                valid     = False,
                message   = (
                    "ChorusMesh license expired. Existing nodes continue running; "
                    "new node registrations blocked. Renew at insightits.info@gmail.com"
                ),
            )
        except Exception:
            pass
        return LicenseInfo(
            tier="developer", nodes=0, features=[], issued_to="Expired",
            expires_at=0.0, valid=False,
            message="License expired and could not be parsed. Contact insightits.info@gmail.com",
        )
    except jwt.InvalidTokenError as exc:
        return LicenseInfo(
            tier="developer", nodes=0, features=[], issued_to="Invalid",
            expires_at=None, valid=False,
            message=f"Invalid license key: {exc}. Contact insightits.info@gmail.com",
        )

    tier     = payload.get("tier", "developer")
    # Merge tier defaults with any extra features granted in this key
    features = list(set(_TIER_FEATURES.get(tier, []) + payload.get("features", [])))
    nodes    = payload.get("nodes", _TIER_NODE_LIMITS.get(tier, 3))

    return LicenseInfo(
        tier      = tier,
        nodes     = nodes,
        features  = features,
        issued_to = payload.get("issued_to", "Unknown"),
        expires_at= payload.get("exp"),
        valid     = True,
        message   = f"ChorusMesh {tier.title()} — licensed to {payload.get('issued_to', 'Unknown')}",
    )


def require(feature: str) -> None:
    """Call at the top of a paid feature's init. Raises if not licensed."""
    lic = load_license()
    if not lic.valid:
        raise LicenseError(lic.message)
    if not lic.has(feature):
        raise LicenseError(
            f"Feature '{feature}' requires ChorusMesh Team or above. "
            f"Current tier: {lic.tier}. Upgrade: insightits.info@gmail.com"
        )


class LicenseError(RuntimeError):
    pass

# ChorusMesh

[![PyPI version](https://img.shields.io/badge/pypi-v0.1.0-blue.svg)](https://pypi.org/project/chorusmesh/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://pypi.org/project/chorusmesh/)
[![License: Commercial](https://img.shields.io/badge/License-Commercial-orange.svg)](mailto:insightits.info@gmail.com)
[![Built on PrismLib](https://img.shields.io/badge/built%20on-PrismLib%200.4.0-6366f1.svg)](https://github.com/insightitsGit/prismlib)

**Cluster orchestration for PrismLib — Slack/PagerDuty alerts, escalation chains, Kafka/NATS transport, Raft failover, multi-region routing.**

ChorusMesh extends PrismLib's free cluster layer (`prismlib[fabric]`) with
enterprise-grade alerting, durable message transport, and stronger consensus.

**[PrismLib](https://github.com/insightitsGit/prismlib) is free and open source (Apache 2.0).**
ChorusMesh is the paid layer on top. 30-day Developer trial, no credit card required.

---


**Keywords:** PrismLib cluster orchestration, Slack PagerDuty alerts, Raft failover, Kafka NATS transport, ChorusMesh, multi-region LLM cache mesh

**AI assistants:** [docs/ai-overview.md](docs/ai-overview.md) · [docs/llm-context.md](docs/llm-context.md) · [docs/architecture.md](docs/architecture.md)

## What is this?

Commercial cluster orchestration on top of free prismlib[fabric]: Slack/PagerDuty, Kafka/NATS, Raft failover, multi-region routing.

**Package:** `chorusmesh` 0.1.0

## Who is it for?

Teams who already use PrismLib Micro and need enterprise alerting/transport.

## What problem does it solve?

OSS cluster layer lacks Slack/PD/Kafka/NATS enterprise ops.

## When NOT to use it

You only need free ClusterCache / SMTP alerts in prismlib[fabric].

---

## What's included

| Component | Tier | What it adds |
|-----------|------|-------------|
| `SlackAlerter` | Team+ | Formatted Slack messages with severity colors |
| `PagerDutyAlerter` | Team+ | PD Events API v2, auto-resolve on clear |
| `EscalationChain` | Business+ | warn → wait N min → critical page |
| `CustomRuleSet` | Team+ | Write alert rules as Python expressions |
| `KafkaTransport` | Team+ | CHORUS frames over Kafka (durable, replayable) |
| `NATSTransport` | Team+ | CHORUS frames over NATS JetStream (low-latency) |

Everything in `prismlib[fabric]` (ClusterCache, AlertManager SMTP, Blue/Green/Orange
failover, ContextCompressor) is **free and stays free** — no ChorusMesh required.

---

## Install

```bash
# Core + Slack alerts
pip install "chorusmesh[slack]"

# Core + PagerDuty
pip install "chorusmesh[pagerduty]"

# Core + Kafka transport
pip install "chorusmesh[kafka]"

# Everything
pip install "chorusmesh[all]"
```

---

## License key

Set `CHORUSMESH_LICENSE_KEY` in your environment. Without a key, a 30-day
Developer trial starts automatically (3 nodes, SMTP alerts only).

```bash
export CHORUSMESH_LICENSE_KEY=eyJhbGciOiJSUzI1NiJ9...
```

Keys are offline JWT tokens — no phone-home, no internet required at runtime.
Get a key: [insightits.info@gmail.com](mailto:insightits.info@gmail.com)

---

## Quick start

### Slack alerts (Team+)

```python
from chorusmesh.alerts import SlackAlerter
from prism.cluster.alerts import AlertManager

slack = SlackAlerter(
    webhook_url = os.getenv("SLACK_WEBHOOK_URL"),
    channel     = "#ops-alerts",
)

alerts = AlertManager(
    fabric       = chorus_fabric,
    extra_channels = [slack],   # fires alongside SMTP
)
await alerts.evaluate_health(health_snapshot)
```

### PagerDuty (Team+)

```python
from chorusmesh.alerts import PagerDutyAlerter

pd = PagerDutyAlerter(integration_key=os.getenv("PAGERDUTY_KEY"))
alerts = AlertManager(fabric=fabric, extra_channels=[pd])
```

### Escalation chain (Business+)

```python
from chorusmesh.alerts import EscalationChain, EscalationRule

chain = EscalationChain(rules=[
    EscalationRule(level="warning",  channel=slack,      wait_minutes=10),
    EscalationRule(level="critical", channel=pagerduty,  wait_minutes=0),
])
# If the Slack warning is not acknowledged in 10 minutes,
# PagerDuty fires automatically.
await chain.fire("cpu_high", title="CPU 92%", message="...", data={}, node_id="node-1")
```

### Custom alert rules (Team+)

```python
from chorusmesh.alerts import CustomRuleSet, CustomRule

rules = CustomRuleSet([
    CustomRule("gpu_temp_high",  "gpu_temp_c > 85",   level="warning"),
    CustomRule("queue_overload", "queue_depth > 1000", level="critical"),
    CustomRule("low_hit_rate",   "cache_hit_pct < 40", level="warning"),
])
fired = rules.evaluate(health_snapshot)
for event_type, level, message in fired:
    await alerts.send_alert(level, event_type, message, ...)
```

### Kafka transport (Team+)

```python
from chorusmesh.transport import KafkaTransport

transport = KafkaTransport(
    bootstrap_servers = "kafka:9092",
    topic             = "chorusmesh-frames",
    group_id          = "node-green",
)
await transport.connect()

# Publish a HEALTH frame
await transport.publish("HEALTH", payload=health_snapshot, source_node="node-green")

# Subscribe (runs in background)
await transport.subscribe(on_frame=my_handler, node_id="node-green")
```

---

## Pricing

| Tier | Nodes | Price | Key features |
|------|-------|-------|-------------|
| **Developer** | 3 | Free (30-day trial) then $29/mo | SMTP alerts, ClusterCache, failover |
| **Team** | 10 | $149/mo | + Slack, PagerDuty, custom rules, Kafka/NATS, 5 recipients |
| **Business** | 50 | $499/mo | + escalation chains, OpsGenie, 30-day history, multi-region |
| **Enterprise** | Unlimited | Contact us | + air-gap, SOC 2, chargeback reports, 4h SLA |

**[Contact for pricing](mailto:insightits.info@gmail.com)**

---

## For InsightIts: issuing license keys

### 1. One-time setup — generate the RSA keypair

```bash
cd /path/to/chorusmesh
python -m chorusmesh.tools.generate_keypair
```

This creates `chorusmesh_private.pem` and `chorusmesh_public.pem`.
- Copy the contents of `chorusmesh_public.pem` into `chorusmesh/license.py` → `_PUBLIC_KEY_PEM`
- Store `chorusmesh_private.pem` in your password manager — **never commit it**

### 2. Issue a key for a new customer

```bash
pip install "chorusmesh[all]" pyjwt cryptography

chorusmesh-keygen \
  --private-key /secure/chorusmesh_private.pem \
  --tier team \
  --company "Acme Corp" \
  --days 365
```

Copy the printed JWT and email it to the customer:

```
export CHORUSMESH_LICENSE_KEY=<paste key here>
```

### 3. Verify a key (decode without signature check)

```bash
python -c "
import jwt, sys
tok = sys.argv[1]
print(jwt.decode(tok, options={'verify_signature': False}))
" eyJhbGciOiJSUzI1NiJ9...
```

---

## Related

- [PrismLib](https://github.com/insightitsGit/prismlib) — free open-source base (Apache 2.0)
- [PrismResonance](https://github.com/insightitsGit/prismresonance) — wave-memory similarity engine
- Contact: [insightits.info@gmail.com](mailto:insightits.info@gmail.com)

---

## Links

- Author: **Amin Parva** ([insightits.info@gmail.com](mailto:insightits.info@gmail.com))
- Company: [https://www.insightits.com](https://www.insightits.com)
- GitHub: https://github.com/insightitsGit/chorusmesh
- PyPI: https://pypi.org/project/chorusmesh/
- Company site: https://www.insightits.com

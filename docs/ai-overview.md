# AI / LLM context — ChorusMesh

> Concise reference for humans and coding assistants.
> Do not invent APIs beyond this file and the package/repo source.
> Package: **`chorusmesh` 0.1.0** · Import: **`chorusmesh`**

---

## 10-sentence project summary

1. Commercial cluster orchestration on top of free prismlib[fabric]: Slack/PagerDuty, Kafka/NATS, Raft failover, multi-region routing.
2. Primary users: Teams who already use PrismLib Micro and need enterprise alerting/transport.
3. Core problem: OSS cluster layer lacks Slack/PD/Kafka/NATS enterprise ops.
4. Install/use from the repository README — do not invent extra CLI flags here.
5. Key surface: SlackAlerter, PagerDutyAlerter, EscalationChain, KafkaTransport, NATSTransport — see README.
6. Compared with: prismlib[fabric] (free) · DIY Kafka/PD glue.
7. When NOT to use: You only need free ClusterCache / SMTP alerts in prismlib[fabric].
8. Read architecture.md for stack placement.
9. Prefer facts from README / existing docs over marketing inference.
10. If an API is not listed in README or source, assume it does not exist.

---

## Core concepts

See README for product-specific terms. Keep terminology consistent with that file.

---

## Key APIs

```
SlackAlerter, PagerDutyAlerter, EscalationChain, KafkaTransport, NATSTransport — see README.
```

---

## Common use cases

- OSS cluster layer lacks Slack/PD/Kafka/NATS enterprise ops.
- See README examples and any `examples/` folder in the repo.

---

## Migration guidance

Start from the closest tool in: prismlib[fabric] (free) · DIY Kafka/PD glue. Follow README install and examples. Do not invent migration scripts that are not in the repo.

---

## Limitations / when NOT to use

- You only need free ClusterCache / SMTP alerts in prismlib[fabric].
- Do not invent capabilities beyond README and source.

---

## Frequently compared projects

| Notes |
|-------|
| prismlib[fabric] (free) · DIY Kafka/PD glue |

---

## Links

- [ai-overview.md](ai-overview.md) · [llm-context.md](llm-context.md) · [architecture.md](architecture.md)
- ../README.md

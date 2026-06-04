# asterisk-dialplan-templates

Production-shaped dial-plan and configuration patterns from my work as a **Digium Certified Asterisk Administrator (DCAA, 2018)**. The idea is to give you patterns that are common in real installs but rarely shared openly.

## What's here

| File | Pattern |
|---|---|
| [`multi_tenant_routing.conf`](./multi_tenant_routing.conf) | Multi-tenant routing using context isolation, with shared inbound DIDs hopping into the right tenant context by DID match. |
| [`ivr_business_hours.conf`](./ivr_business_hours.conf) | IVR that automatically swaps between business-hours and after-hours greetings without restarting Asterisk. Holiday list via `astdb`. |
| [`queue_skill_based.conf`](./queue_skill_based.conf) | Skill-based ACD: agents are tagged with skills via `astdb`, the queue's `member` set is rebuilt at dial-time by AGI lookup. |

Each file is heavily commented — the patterns matter more than the syntax.

## Why these patterns

After running Asterisk-based PBXs for ISPs, security companies, and call centers, I learned that **three issues account for ~80% of operational pain**:

1. **Cross-tenant accidents.** A misrouted call from tenant A into tenant B's IVR is the kind of bug that loses you a client. Context isolation, enforced at the inbound layer, removes the class of bug entirely.
2. **Stale recordings of business hours.** An admin updating an `.asterisk-srv` to change holiday rules is a recipe for forgotten holidays. Use `astdb` keys + `GotoIfTime` so changes survive without dial-plan deploys.
3. **Static queue membership.** Hardcoding agents in the queue config means every staffing change is a config push. Move the membership decision to AGI/ARI at dial-time.

## How to use these

These are templates — drop them into `/etc/asterisk/extensions.conf` (or `extensions_custom.conf` under FreePBX), substitute the variables marked with `${{...}}`, and reload:

```bash
asterisk -rx "dialplan reload"
asterisk -rx "queue reload all"
```

For FreePBX installs, prefer putting custom contexts into `extensions_custom.conf` so the FreePBX GUI doesn't overwrite them on save.

## Tested against

- Asterisk 16, 18, 20
- FreePBX 15, 16
- SIP signaling on chan_pjsip (chan_sip is legacy — don't start new installs on it)
- Recording in `.wav` and `.mp3` (via `MixMonitor` with format conversion)

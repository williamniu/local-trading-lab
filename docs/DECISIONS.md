# Decisions
2026-10-21 — User approved LTL-001 v1 after a one-question-at-a-time interview.
- Actual goal: unattended evidence-producing work, low manual maintenance, reliable restart recovery.
- Technical route is a reference, not mandatory; prefer mature tools and simple implementation.
- Try installed Python 3.12 with official Freqtrade 2026.9 in project .venv. Official ARM64 guidance prefers Docker; native compatibility is a gate, not a confirmed fact.
- Do not start existing Docker Desktop automatically: doing so could affect other containers.
- Use reviewed trend/mean-reversion templates and constrained proposals, never arbitrary model-generated code.
- Candidate versions and pause resumption require separate local human decisions.
- User-level LaunchAgent authorized; actual Mac reboot remains user initiated.

2026-10-21 — Coinbase source history contains genuine missing 5-minute buckets (first observed 2026-05-08). A narrower same-source request did not return the missing buckets. Preserve full raw requests and source quality; use only the latest common contiguous UTC-day suffix for backtests. No forward-fill, cross-source splice or claim of 180 complete days. If too short, strategy evidence remains insufficient.

2026-10-22 UTC — Runtime decisions after local verification
- Native Python 3.12/Freqtrade works for actual backtests, native Hyperopt, eight saved FreqAI model artifacts, and isolated dry-run round trips. No Docker daemon required. Upstream ARM64 and generic exchange support limits remain documented.
- Runtime and candidate research are separate processes/databases. FreqAI auto retraining stays disabled; the candidate produced zero trades and no validated incremental value.
- Daily history and per-dataset/code Hyperopt plus one local-model research cycle per 12 hours are bounded by 20 trial units per UTC day. Multi-window jobs defer without resetting state when fewer than four units remain. Official development acceptance probes are recorded separately from autonomous search budget.
- Freqtrade dry-run market execution is used, with extra post-hoc 15bp per-side execution-cost stress in research. No maker fill model is claimed.
- Existing local Ollama was probed and used; no model download or global service change. Unavailable/invalid model output is visible DEGRADED research.
- Stable-code process recovery passed after one initial 75s readiness failure. Cold startup is observable work, not instant readiness. Mac boot validation remains separate.
- Old-backup recovery retains the most recent loss-event timestamp and holds trading if financial history predates that event. Only a valid recovered ledger and explicit human decision can resume.

2026-10-22 — User explicitly approved LTL-001 v2 minimal changes and adversarial review.
- Preserve original observation samples, archived r0001 result, paper ledger, durable jobs/budgets, approval authority and risk latches. Independent r0002 starts only after current-source engineering checks and complete readiness.
- Separate observed offline before console login from recovery after login; neither contributes to 24 healthy active hours. Unknown timing cannot pass.
- Complete launchd readiness within 120 seconds after actual console login is a new-boot acceptance gate, not a measured promise. Only user-initiated physical reboot and elapsed healthy time can complete the final gates.
- Retain the original LaunchAgent process policy; no evidence currently justifies a global or priority change. Defer pandas/history imports off the supervisor path and enforce matching-source adoption of owned children.
- Preserve every measured failure; do not equate warm import speed, process recovery, a ready page or an engineering receipt with real cold-login recovery.

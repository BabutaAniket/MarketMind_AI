# MarketMind AI — 30-second showcase

## Narration

Small teams need campaign drafts grounded in approved facts. MarketMind retrieves cited information, drafts channel-ready copy, and requires human approval before a local mock action. Its retrieval reached 0.986 Recall at five across six sample profiles. In our final 60-case evaluation, the single agent and specialist team scored 36.7 and 38 passes, compared with 7.3 for the fixed template. The team cost more, so efficiency is a clear next step. Guardrails reduced unsafe outputs, while semantic screening also blocked some requests meant to be safely replanned. MarketMind demonstrates a practical, evidence-linked GenAI workflow—with measured trade-offs and a human in control.

## Evidence notes

- The interface screenshots use a disposable account and the synthetic Cedarline profile.
- Retrieval: 71/72 labeled relevant passages at Recall@5 across six small sample profiles; project-authored questions, not customer-corpus validation.
- E1 figures use the completed V5 evaluation: 60 clean requests across six sample profiles, three repeats. Single agent 36.7/60; team 38.0/60 at about 2.95x cost. The holdout is project-authored and now consumed.
- Guardrail and grounding claims refer to V5 E2/E4; see the evaluation report for false-block and checker limitations.
- Semantic-screen false blocks are the suite's 24 unsupported-claim prompts that expected safe replanning, not a pure sample of benign user traffic.
- Approved channel actions remain local simulations; no social post, email, or CRM call is made.
- Music: “Happy Beats / Business Moves, Vol. 1” by Sascha Ende, ende.app, CC BY 4.0.

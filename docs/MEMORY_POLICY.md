# Memory and feedback policy

MarketMind keeps only human-reviewed feedback that can improve later drafts. This is an application memory layer. It is not model training.

## What is saved, and when

| Record | Saved when | File |
|---|---|---|
| Company knowledge (profile and source text) | The signed-in user clicks save | `data/output/users/<user UUID>/knowledge_base.json` |
| Latest campaign plan | A plan is created | `data/output/users/<user UUID>/campaign_plan.json` |
| Feedback record: contact-redacted request and correction, decision, lesson, draft, source references, timestamp | The reviewer approves or rejects | `data/output/users/<user UUID>/feedback_records.jsonl` |
| Approved lesson | The reviewer **approves** | `data/output/users/<user UUID>/approved_lessons.jsonl` |
| Approval actions and their status | An action is prepared or decided | `data/output/users/<user UUID>/actions.json` |
| Leads | An approved `write_lead` action executes | `data/output/users/<user UUID>/leads.jsonl` |
| Workflow checkpoint | A LangGraph workflow is run | `data/output/users/<user UUID>/workflow-checkpoints.sqlite` |

## What guides future prompts

Only records with `human_approved: true`, and at most the latest five. Lessons shape style, safety and wording. They are never treated as facts: product facts must come from the saved knowledge and the retrieved passages.

Email addresses and Indian phone numbers are masked when company source text, campaign requests and feedback fields are stored or checkpointed. Explicit lead contact fields are stored locally after approval because they are part of the lead record.

Not used: rejected drafts, unreviewed model output, unconfirmed claims, keys or passwords. Rejected feedback stays in the audit file only.

## Who can read it

The web app requires a local account and routes each request to a workspace folder for the signed-in user. Accounts/sessions are stored in `data/output/accounts.sqlite`. Anyone with filesystem access to the machine can still read these files. Registration is open; there is no email verification, password reset, roles, MFA, or login rate limit. Desktop apps use shared legacy files and do not use web accounts. This is not a production access-control boundary.

## Correction and deletion

- **Correct a lesson**: save a new approved lesson; to remove the old one, delete its line in the user's workspace.
- **Delete a lesson**: remove its line from that workspace's `approved_lessons.jsonl`. It stops influencing prompts at the next generation. Keep the audit line in `feedback_records.jsonl` only if the project policy requires an audit trail.
- **Delete a lead or action**: edit that workspace's `leads.jsonl` or `actions.json`.
- **Delete a user workspace**: remove `data/output/users/<user UUID>` after confirming the ID and policy. Account deletion/session revocation is not exposed as a user-facing feature yet.
- **Delete everything**: stop the app and clear the contents of `data/output`; this also removes all accounts and checkpoints.

## Evaluation rule

The evaluation reflection cycle is separate from signed-in user memory:

- Reflection candidates are generated from development-split findings only and remain pending in `scripts/eval/reflection_proposals_v3.json`.
- A named person must approve, reject, or edit-and-approve every proposal and record a reason before a playbook can be frozen.
- Only approved lessons enter `scripts/eval/playbook_v3.json`; rejected candidates and their reasons remain in the review record for audit and are never retrieved for prompts.
- The frozen file records the development case-set digest, reviewer, approval decisions, and lesson checksum. The experiment runner refuses v3 playbooks that are not frozen, reviewed, and checksum-valid.
- Freeze the approved lesson set before any held-out run. Do not add or remove lessons after viewing held-out results; retire that set and create a new protected one before further tuning.

The earlier `playbook_v2.json` was produced by a builder that set `human_approved` before an individual review. Its E3 comparison is historical ablation evidence, not proof that the human-review requirement was met.

## Short-term context

The campaign API accepts an optional ordered `conversation_history` of user and assistant messages. Before checkpointing or adding it to a model request, MarketMind keeps only the newest 12 complete messages and at most 6,000 characters, drops older messages when either limit is reached, and masks supported email/Indian-phone patterns. System messages are not accepted as history. The bounded window is available to the strategy/content specialists as context and to retrieval as a query hint; it is not evidence for product facts. Retrieved company passages remain the source of factual claims. The app does not create an LLM summary of older messages.

The workflow records provided/retained counts in a `short_term_memory` event. The window is request-scoped and checkpointed for that workflow only; a later workflow receives no prior history unless the client deliberately supplies it.

## Human control

No feedback record publishes content, sends a message, changes a CRM or performs an external action.

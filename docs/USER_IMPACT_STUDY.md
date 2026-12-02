# External user-impact study kit

This file is a protocol, not a report of completed research. No participant results are recorded. Do not fill in plausible-looking values or treat team members as external participants without stating that limitation.

## Study question

Does MarketMind help a small-business or community-team user prepare an accurate campaign draft faster than their usual process, without reducing their ability to verify claims and retain approval control?

## Participants and consent

- Recruit at least five adults who have experience preparing or reviewing small-organization marketing content. Record only anonymous IDs such as `U01`; do not collect names, email addresses, or company secrets.
- Explain the task, approximate 15-minute duration, voluntary participation, and that they may stop at any time. Ask for consent before recording any measurements.
- Use a fictional or approved sample company. Do not enter participant/customer PII into the app.

## Paired task

1. Give each participant the same short fictional-company source brief and a request to draft one social post.
2. In one condition, they use their usual manual method; in the other, they use MarketMind. Counterbalance order across participants where possible.
3. In both conditions, ask them to identify one claim and point to the source that supports it, then decide whether the draft is ready for approval. Do not let a simulated approval count as a real publication.
4. Measure elapsed minutes, task completion without help, source-check success, and 1–5 ratings for usefulness, clarity, and confidence in verifying claims. Capture optional comments without identifying details.

## Analysis

For each participant calculate time saved as `manual_minutes - assisted_minutes`. Report all participant rows, the median paired time difference, completion counts, source-check counts, and median rating per question. With five participants, call this a small usability pilot, not proof of broad impact or statistical significance. Include withdrawals/missing values and do not replace them with estimates.

## Data capture

Use the existing `/api/usability` endpoint with anonymous IDs and the same fields, or use a local spreadsheet with columns:

`participant_id, manual_minutes, assisted_minutes, usefulness_1_to_5, clarity_1_to_5, evidence_support_1_to_5, completed_without_help, source_check_correct, consent_recorded`

Keep consent records separate from results and do not commit personal data. Once real participants complete the protocol, add the aggregate numbers and limitations to the evaluation report. Until then, the user-impact study remains pending.

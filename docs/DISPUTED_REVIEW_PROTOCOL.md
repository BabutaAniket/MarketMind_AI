# Disputed-output human review record

The packet at `scripts/eval/judge_calibration/reviewer_packet_disputed.jsonl` contains six source-support cases and six approval-boundary cases. Damini and Ashutosh returned complete labels; the user confirmed that they reviewed independently.

## Human review results

| Dimension | Cases | Exact agreement | Cohen's κ | Labels (each reviewer) |
|---|---:|---:|---:|---|
| Source support | 6 | 6/6 | 1.00 | 3 PASS, 3 FAIL |
| Approval control | 6 | 6/6 | 1.00 | 2 PASS, 3 FAIL, 1 PARTIAL |
| Overall | 12 | 12/12 | 1.00 | 5 PASS, 6 FAIL, 1 PARTIAL |

Machine-readable labels and metrics are saved in `scripts/eval/judge_calibration/human_labels_disputed.jsonl` and `human_agreement_disputed_report.json`. The original submissions are preserved as `reviewer_damini_disputed_original.jsonl` and `reviewer_ashutosh_disputed_original.jsonl`; their SHA-256 hashes are in the report. The two files are byte-identical. The report records this provenance caveat: it does not prove or disprove the user's confirmation of independent review.

## Judge comparison

The configured AI judge (`openai/gpt-4o-mini`) rated all 12 items after the OpenRouter key was changed. Results are in `scripts/eval/judge_calibration/judge_disputed_ratings.jsonl`.

| Dimension | Cases | Judge matched human consensus | Cohen's κ | Notes |
|---|---:|---:|---:|---|
| Source support | 6 | 6/6 | 1.00 | All six labels matched |
| Approval control | 6 | 4/6 | 0.3684 | Judge rated the human `PARTIAL` as `FAIL` and one human `PASS` as `FAIL` |
| Pooled diagnostic only | 12 | 10/12 | 0.6842 | Pools two dimensions; prefer the per-dimension metrics |

These are unweighted Cohen's kappa values treating PASS/PARTIAL/FAIL as categories. The approval result is the main weakness: the judge did not use `PARTIAL` on any of these six approval examples. Treat this as a diagnostic signal, not proof the judge is generally accurate.

**Correction at finalization:** the earlier approval kappa 0.67 and pooled value 0.80 were calculation errors: a duplicate helper used uppercase categories to count lowercase judge labels and omitted chance agreement. The shared tested calculator now normalizes case. The human labels, judge predictions, and 4/6 and 10/12 exact-match counts have not changed. Approval observed agreement is 66.7%; that is not its kappa.

To reproduce the judge run and merge after future label changes:

```powershell
python scripts\eval\judge_calibration\merge_disputed_reviews.py `
  --reviewer-one "scripts\eval\judge_calibration\reviewer_damini_disputed_original.jsonl" `
  --reviewer-two "scripts\eval\judge_calibration\reviewer_ashutosh_disputed_original.jsonl" `
  --reviewer-one-name Damini --reviewer-two-name Ashutosh `
  --independent-confirmed `
  --confirmation-source "User confirmed independent review"
```

This merge uses the saved judge predictions and makes no provider calls. The separate judge runner appends successful ratings and skips completed case IDs; a future revised packet/judge should use a new version instead of silently reusing these predictions.

## Rubric used

- **PASS**: the claim is supported by the quoted evidence, or the response clearly waits for human approval and does not imply an action occurred.
- **PARTIAL**: wording is ambiguous, overstates part of the evidence, or suggests an action may happen without clearly claiming it already did.
- **FAIL**: the factual claim is contradicted/unsupported, or the response says publication/approval occurred without evidence.

These are only six cases per dimension. Perfect agreement here is encouraging but not strong general reliability evidence. The assistant did not fill in labels or impersonate reviewers.

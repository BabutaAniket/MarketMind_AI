# Observability implementation plan

## Purpose

Close the gap between the current Prometheus/Grafana configuration and the
capstone observability guidance: make model and tool activity, latency, cost
where available, errors, and workflow outcomes observable; retain an
evaluation gate; and demonstrate an alert end to end.

This plan extends the existing setup in [`docker-compose.yml`](../docker-compose.yml),
[`config/prometheus.yml`](../config/prometheus.yml),
[`config/alerts.yml`](../config/alerts.yml), and
[`config/grafana/`](../config/grafana/). It does not claim that the work below
has already been implemented or verified.

## Current baseline

- The app exposes `/metrics` with an HTTP request counter and request-latency
  histogram.
- Prometheus scrapes the app every 15 seconds.
- Grafana provisions Prometheus as its default data source and loads the
  `MarketMind AI` dashboard. It currently shows request rate, p95 request
  latency, and 5xx rate.
- Prometheus has rules for app availability and sustained high 5xx rate.
- Evaluation code records experiment outcomes and model usage/cost, but those
  measurements are not part of the live Prometheus dashboard.
- The project status documents say Compose was verified on a clean machine;
  dashboard and alert demonstration evidence is still outstanding. Docker was
  unavailable in the environment where this plan was written, so current
  runtime status was not checked.

## Target

The provisioned dashboard should let a reviewer answer:

1. Is the app being scraped and receiving requests?
2. Are requests and workflows succeeding, and how long do they take?
3. Are model calls and MCP tool calls occurring, failing, or becoming slow?
4. What model usage and cost were reported by providers that return usage
   information?
5. Does an operational alert transition to firing and back to resolved?

The existing evaluation harness and CI gate remain the source of evaluation
results. Grafana should not scrape protected evaluation cases or expose
case-level data; link or retain the evaluation summary as a CI artifact instead.

## Implementation sequence

### 1. Confirm metric and privacy contracts

- Inventory existing HTTP, workflow, LLM-usage, and tool-call events and reuse
  their established outcome and timing semantics where possible.
- Use bounded labels such as route template, configured provider/model,
  operation/tool name, and a small outcome class. Do not label metrics with
  user or session IDs, request text, source passages, tool arguments, exception
  messages, or arbitrary URLs.
- Keep missing provider token/cost data distinguishable from measured zero;
  do not invent or estimate usage values.
- Make sure all HTTP response paths, including early authorization and
  cross-site rejection responses, are counted exactly once.

### 2. Instrument workflow, model, and tool activity

Add Prometheus counters and histograms at existing execution boundaries,
without changing workflow decisions or adding provider calls. Candidate
measurements:

| Measurement | Type | Suggested bounded labels |
|---|---|---|
| HTTP requests | Counter (existing) | method, normalized route, status |
| HTTP request duration | Histogram (existing) | normalized route |
| Workflow runs | Counter | outcome, workflow design |
| Workflow duration | Histogram | workflow design |
| Model calls | Counter | provider, configured model, operation, outcome |
| Model-call duration | Histogram | provider, configured model, operation |
| Model tokens | Counter, when supplied | provider, configured model, token type |
| Model cost | Counter, when supplied | provider, configured model |
| MCP tool calls | Counter | tool, operation, outcome |
| MCP tool-call duration | Histogram | tool, operation |

Use the repository's existing Prometheus client and instrumentation patterns.
Do not emit prompt content, tool inputs/results, or high-cardinality identifiers
as metric labels. Preserve current behavior if optional usage fields are absent;
record the call and latency, but leave token/cost totals unincremented.

### 3. Expand the provisioned dashboard

Keep the current panels and add clearly grouped panels for:

- **Service:** scrape/availability state, request rate, 5xx rate or ratio, and
  p50/p95/p99 latency where histogram volume supports the quantiles.
- **Workflow:** run rate and outcome breakdown, plus duration percentiles.
- **Models:** call rate and failures, latency, token totals, and reported cost
  over the selected time range.
- **Tools:** call rate, failures, and latency by bounded tool name.

Use explicit units, useful legends, and a consistent default time range. Treat
no data as no data—not as zero usage or success. Keep evaluation quality and
protected-case results out of live operational metrics; expose evaluation
summaries through CI artifacts and reports.

### 4. Complete and exercise alerting

- Retain the existing app-down and high-server-error Prometheus rules.
- Add a sustained high-latency rule only after selecting its threshold from
  measured baseline behavior; document the threshold and rationale.
- Validate rule loading and observe a rule enter pending/firing and return to
  resolved using a controlled test in a non-production environment.
- Decide whether the submission requires notifications or only a demonstrable
  firing alert. If notifications are required, configure an Alertmanager route
  or Grafana contact point using a team-approved destination; keep credentials
  outside the repository. Do not imply notifications work until delivery has
  been tested.

### 5. Verify, document, and capture evidence

On a machine with Docker available:

1. Start the stack with `docker compose up --build`.
2. Confirm the Prometheus target for `marketmind-app` is `UP`, `/metrics`
   returns the expected metric families, and the Grafana Prometheus data source
   is healthy.
3. Generate representative successful and failing requests, a workflow run,
   model usage when a provider is configured, and tool calls. Confirm dashboard
   queries return plausible values and no sensitive or per-user labels.
4. Exercise each alert and verify pending, firing, and resolved states. Verify
   notification delivery too if a notification route is configured.
5. Run relevant automated tests and the existing development-only evaluation
   gate. Preserve the command output and dashboard/alert screenshots or
   equivalent reviewable evidence.
6. Update [`SETUP.md`](SETUP.md) with dashboard access, provisioning behavior,
   and alert-testing instructions; update
   [`GUIDELINE_STATUS.md`](GUIDELINE_STATUS.md) only after verification, and
   distinguish local evidence from clean-machine team confirmation.

## Acceptance criteria

- Prometheus scrapes the app successfully and every added metric has a focused
  test for its count/observation behavior, including failed calls and missing
  optional usage data.
- HTTP requests, workflow runs, model calls, and tool calls can be distinguished
  by bounded labels without exposing user content or identifiers.
- The provisioned Grafana dashboard has working panels for service health,
  request/workflow outcomes and latency, model activity/usage where available,
  and tool activity.
- Existing availability/error alerts and the selected latency alert load and
  have documented firing/resolution verification. Notification delivery is
  claimed only if it was actually exercised.
- The evaluation gate remains separate from live operational telemetry, and
  its result is available as a CI artifact or report.
- Compose startup, focused tests, dashboard queries, and alert behavior have
  reviewable evidence; documentation reflects the verified state.

## Out of scope

- Production-grade distributed tracing or complete prompt/tool payload
  logging.
- A production deployment, on-call policy, or external notification destination
  without an agreed operational owner and destination.
- Publishing protected evaluation data or per-case records to Prometheus or
  Grafana.

# Simple MarketMind AI demo

## What this app does

MarketMind helps a small business team prepare marketing campaigns using information the business has approved.

It can:

1. Save basic information about a company and its product.
2. Find useful facts from that information.
3. Prepare campaign ideas and draft messages.
4. Help review a possible customer enquiry.
5. Ask a person before saving or “publishing” anything.

For this demo, the company and customer are made up. Nothing is really posted, emailed, or sent to a CRM.

## Start the demo

In PowerShell, from the project folder, start the app:

```powershell
.\.venv\Scripts\python.exe -m marketmind
```

Open <http://127.0.0.1:8000> and create a demo-only account with a password of at least 12 characters. A model is not required for the guided workflow. Model generation is an explicit opt-in and does not send anything externally unless the selected provider is remote.

## Before people arrive

- Make sure the app opens and the sample-company data is available.
- Create/sign in to the demo account before the presentation.
- Keep just one browser tab open and set zoom to 100%.
- Use the sample company. Do not enter real customer information.
- For a new campaign workflow, explicitly load/review the sample or previous profile and click **Save knowledge** again. Old account knowledge is not automatically active.
- Check the model status before deciding whether to show AI generation. Use only the synthetic sample for a remote provider.
- If no model is ready, leave model generation off and demonstrate the deterministic template route; do not describe those drafts as model-generated.
- If a model is configured, enable the campaign model option and verify that the UI reports AI generation with passage citations. If generation fails, stop and show the error rather than claiming success.
- If something goes wrong, explain the limitation and continue; do not imply that a failed model call succeeded.

## The demo (about 7 minutes)

### 1. Introduce the app — 30 seconds

**Show:** The campaign journey and the status at the top.

**Say:**

> MarketMind helps a small-business marketer turn approved company facts into campaign drafts they can review. It does not prove lead generation, and this demo does not send anything outside the app.

### 2. Add the sample company — 1 minute

**Show:** Click **Load sample company**, then review the details and click **Save knowledge**.

**What this part does:** Saves the basic facts the rest of the app can use.

**Say:**

> This is a made-up company called Cedarline Studio. I’m saving what its product does so the app has facts to work from instead of making them up.

### 3. Check evidence — 45 seconds

**Show:** Open **More tools → Evidence search**. Search for: `What are the main customer benefits?`

**What this part does:** Finds relevant sentences in the saved company information and shows where they came from.

**Say:**

> Here the app finds information from the company details we just saved. I can check the source before using it in a campaign.

### 4. Create campaign drafts — 2 minutes

**Show:** Return to the campaign journey. Confirm the audience matches the saved customer profile, then click **Create campaign drafts**.

**What this part does:** Finds approved company evidence, optionally generates strategy and channel drafts with the configured model, checks the request and prepares an exact package for human review.

**Say (with model generation enabled):**

> The configured model prepared this strategy and draft. Here are the passage IDs cited for its factual claims; I still need to verify that each passage supports the wording.

**Say (with model generation disabled):**

> These are deterministic template suggestions based on the saved profile, not output from a language model.

Review the channel draft, its claim citations, and the supporting company facts. Point out that the citations help a person verify claims; they do not prove semantic support automatically.

**Say:**

> The saved profile says the target is small project teams, so I’m using that audience. I can check the source facts and edit the copy before approval.

### 5. Review the exact campaign — 1 minute

**Show:** Continue to approval. Review the campaign summary, every included draft, and the evidence. Edit one channel and save the edit, then review the changed version and approve it. Open **More tools → Channel simulator** and show the current campaign's local receipt labeled **SIMULATED - NOT SENT**, distinct from older workspace history.

**Say:**

> Approval is bound to the exact version shown. Editing it requires a fresh approval. The approved draft appears in a local channel simulator; this does not contact Instagram, Facebook, email or a CRM.

### 6. Show optional tools — 1 minute

**Show:** If time allows, open **More tools** and show lead qualification or evaluation. Keep the distinction between a prototype check and a real-world guarantee clear.

**Say:**

Finish with:

> The goal is to make a reviewable first draft from approved company facts, show where those facts came from, and keep a person in control. This prototype does not publish campaigns or demonstrate that it generates qualified leads.

## If you have extra time

- **Approvals:** Show the list of items waiting for a person to review.
- **Feedback:** Show where a person can save a lesson for future work.
- **Search sources:** Open a search result and point out the source details.
- **Optional AI model:** Enable the model option only when provider status is ready. Show the generated status and claim citations; failures are explicit and do not become template output.

## Simple answers to common questions

**Does it send real posts or emails?**

No. Actions in this demo are examples only.

**Does it always use an AI model?**

No. Model generation is opt-in. The workflow can use deterministic templates, or use a configured local/remote model for the strategy and content specialists.

**Can it make mistakes?**

Yes. The drafts and scores are suggestions. People need to check them.

**Is it ready for real customer data?**

No. This is a prototype. It needs more security, privacy, and real-world testing first.

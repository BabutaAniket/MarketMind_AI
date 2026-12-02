"use strict";

const $ = (id) => document.getElementById(id);
const PRIMARY_STEPS = ["company", "campaign", "drafts", "approvals"];
const WORKFLOW_SESSION_KEY = "marketmind.workflowSessionId";
const KNOWLEDGE_TOKEN_KEY = "marketmind.knowledgeToken";
const KNOWLEDGE_USED_KEY = "marketmind.knowledgeTokenUsed";
const CURRENT_ACTION_KEY = "marketmind.currentActionId";
const workflowSessionId = sessionStorage.getItem(WORKFLOW_SESSION_KEY) || crypto.randomUUID();
sessionStorage.setItem(WORKFLOW_SESSION_KEY, workflowSessionId);
let savedProfile = {};
let activeWorkflow = null;
let knowledgeSaved = false;

function knowledgeSessionAccess() {
  return {
    workflow_session_id: workflowSessionId,
    knowledge_token: sessionStorage.getItem(KNOWLEDGE_TOKEN_KEY) || "",
  };
}

function hasActiveKnowledge() {
  return Boolean(sessionStorage.getItem(KNOWLEDGE_TOKEN_KEY))
    && sessionStorage.getItem(KNOWLEDGE_USED_KEY) !== "true";
}

function invalidateKnowledgeActivation() {
  if (!knowledgeSaved && !sessionStorage.getItem(KNOWLEDGE_TOKEN_KEY)) return;
  knowledgeSaved = false;
  savedProfile = {};
  sessionStorage.removeItem(KNOWLEDGE_TOKEN_KEY);
  sessionStorage.removeItem(KNOWLEDGE_USED_KEY);
  refreshStatus();
}

function el(tag, props = {}, children = []) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  for (const child of [].concat(children)) node.append(child);
  return node;
}

async function api(path, body, method) {
  const options = { method: method || (body === undefined ? "GET" : "POST"), headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  if (response.status === 401) {
    window.location.assign("/login");
    throw new Error("Your session has ended. Please sign in again.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.detail || `Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return data;
}

function show(target, content, isError = false) {
  target.replaceChildren(typeof content === "string" ? el("div", { class: "msg" + (isError ? " error" : ""), text: content }) : content);
}

const json = (value) => el("pre", { text: JSON.stringify(value, null, 2) });

async function guarded(button, target, work) {
  button.disabled = true;
  try {
    await work();
  } catch (error) {
    show(target, error.message, true);
  } finally {
    button.disabled = false;
    refreshStatus();
  }
}

function setupTabs(role) {
  const tabs = $("tabs");
  const journey = $("journey");
  const workspaceNav = $("workspace-nav");
  const isAdmin = role === "admin";
  const sections = [...document.querySelectorAll("main section")].filter((section) => (
    isAdmin ? !section.hasAttribute("data-user-only") : !section.hasAttribute("data-admin-only")
  ));
  let selectedUserNav = "";
  document.querySelectorAll("[data-admin-only]").forEach((item) => { item.hidden = !isAdmin; });
  document.querySelectorAll("[data-user-only]").forEach((item) => { item.hidden = isAdmin; });
  document.querySelector(".journey-heading").hidden = !isAdmin;
  document.querySelector(".more-tools").hidden = !isAdmin;
  $("status").hidden = !isAdmin;
  $("sign-out").hidden = !isAdmin;
  workspaceNav.hidden = isAdmin;

  if (!isAdmin) {
    $("company-heading").textContent = "Your brand memory";
    document.querySelector("#campaign h2").textContent = "Set up your campaign";
    document.querySelector("#drafts h2").textContent = "Review your drafts";
    document.querySelector("#approvals h2").textContent = "Review and approve";
    $("save-company").textContent = "Save brand memory";
    $("load-sample").textContent = "Try a sample company";
    document.querySelector("#company .step-actions").hidden = true;
    document.querySelectorAll(".step-actions > button[data-back], .step-actions > span").forEach((item) => {
      item.hidden = true;
    });
  }

  const select = (section, updateHistory = true, userNav = "") => {
    if (!section) return;
    if (userNav) selectedUserNav = userNav;
    else if (!isAdmin) {
      selectedUserNav = ["campaign", "drafts", "approvals"].includes(section.id) ? "campaign" : section.id;
    }
    sections.forEach((s) => s.classList.toggle("active", s === section));
    [...tabs.children].forEach((b) => b.setAttribute("aria-selected", String(b.dataset.target === section.id)));
    [...journey.children].forEach((b) => {
      if (b.dataset.target === section.id) b.setAttribute("aria-current", "step");
      else b.removeAttribute("aria-current");
    });
    [...workspaceNav.children].forEach((b) => {
      b.setAttribute("aria-selected", String(b.dataset.target === selectedUserNav));
    });
    if (section.id === "approvals") {
      if (activeWorkflow) renderApproval(activeWorkflow);
      loadActions();
    }
    if (section.id === "simulator") refreshSimulator();
    if (section.id === "leads") loadLeads();
    if (section.id === "company") loadBrandGuidance().catch((error) => show($("lessons-out"), error.message, true));
    if (section.id === "runs") loadRuns().catch((error) => show($("runs-out"), error.message, true));
    if (section.id === "published") loadPublished().catch((error) => show($("published-out"), error.message, true));
    if (section.id === "monitoring") loadMonitoring().catch((error) => show($("monitoring-out"), error.message, true));
    if (updateHistory) {
      const hash = PRIMARY_STEPS.includes(section.id) ? `#${section.id}` : `#tools-${section.id}`;
      if (window.location.hash !== hash) window.history.pushState({ section: section.id }, "", hash);
    }
  };
  if (isAdmin) {
    sections.forEach((section) => {
      if (!PRIMARY_STEPS.includes(section.id)) {
        tabs.append(el("button", { role: "tab", "data-target": section.id, text: section.dataset.title, onclick: () => select(section) }));
      }
    });
    PRIMARY_STEPS.forEach((id, index) => {
      const section = $(id);
      journey.append(el("button", {
        type: "button",
        "data-target": id,
        text: `${index + 1}. ${section.dataset.title}`,
        onclick: () => select(section),
      }));
    });
  } else {
    [
      { id: "campaign", label: "New campaign" },
      { id: "runs", label: "Runs" },
      { id: "published", label: "Published" },
      { id: "company", label: "Brand memory" },
      { id: "leads", label: "Leads" },
      { id: "monitoring", label: "Monitoring" },
      { id: "profile", label: "Profile" },
    ].forEach(({ id, label }) => {
      workspaceNav.append(el("button", {
        type: "button",
        role: "tab",
        "data-target": id,
        text: label,
        onclick: () => {
          if (id === "campaign" && !knowledgeSaved && !hasActiveKnowledge()) select($("company"), true, id);
          else select($(id), true, id);
        },
      }));
    });
  }
  document.querySelectorAll("[data-next], [data-back]").forEach((button) => {
    button.addEventListener("click", () => select($(button.dataset.next || button.dataset.back)));
  });
  const fromHash = () => {
    const id = window.location.hash.replace(/^#(tools-)?/, "");
    const section = sections.find((item) => item.id === id) || sections[0];
    if (!isAdmin && section.id === "campaign" && !knowledgeSaved && !hasActiveKnowledge()) select($("company"), false, "campaign");
    else select(section, false);
  };
  window.addEventListener("popstate", fromHash);
  fromHash();
  window.openTab = (id) => {
    if (!isAdmin && id === "campaign" && !knowledgeSaved && !hasActiveKnowledge()) select($("company"), true, id);
    else select($(id));
  };
}

async function loadRuns() {
  const data = await api("/api/runs");
  const runs = data.runs || [];
  $("runs-out").replaceChildren(...(runs.length ? runs.map((run) => {
    const card = el("article", { class: "card" }, [
      el("h4", { text: run.company_name || run.objective || "Campaign" }),
      el("p", { class: "meta", text: `${run.status.replaceAll("_", " ")} · ${new Date(run.updated_at * 1000).toLocaleString()}` }),
      el("p", { class: "text", text: run.objective || "No campaign objective recorded." }),
      el("p", { class: "meta", text: `Audience: ${run.audience || "—"} · Channels: ${(run.channels || []).join(", ") || "—"}` }),
    ]);
    card.append(el("button", {
      class: "secondary",
      type: "button",
      text: "Open campaign",
      onclick: (event) => guarded(event.target, $("runs-out"), async () => {
        const workflow = await api(`/api/workflow/${encodeURIComponent(run.thread_id)}`);
        activeWorkflow = workflow;
        sessionStorage.setItem("marketmind.workflow", workflow.thread_id);
        renderWorkflow(workflow);
        window.openTab(workflow.status === "awaiting_approval" ? "approvals" : "drafts");
      }),
    }));
    return card;
  }) : [el("div", { class: "msg", text: "No campaign runs yet. Start a campaign to see it here." })]));
}

async function loadPublished() {
  const data = await api("/api/published");
  const receipts = data.receipts || [];
  $("published-out").replaceChildren(...(receipts.length ? receipts.map((receipt) => el("article", { class: "card published-card" }, [
    el("div", { class: "simulator-card-heading" }, [
      el("h4", { text: `${receipt.campaign_name || "Campaign"} · ${receipt.channel || "Channel"}` }),
      el("span", { class: "tag simulator-tag", text: "SIMULATED — NOT SENT" }),
    ]),
    el("p", { class: "meta", text: new Date(receipt.recorded_at).toLocaleString() }),
    el("p", { class: "text", text: receipt.text || "" }),
    receipt.subject ? el("p", { class: "meta", text: `Subject: ${receipt.subject}` }) : el("span"),
  ])) : [el("div", { class: "msg", text: "No approved campaign simulations yet." })]));
}

async function loadMonitoring() {
  const status = await api("/api/status");
  const model = status.llm || {};
  const modelStatus = model.configured ? "Available" : "Not configured";
  $("monitoring-out").replaceChildren(
    el("article", { class: "card" }, [
      el("h4", { text: "Workspace" }),
      el("p", { class: "text", text: status.company ? `Brand memory: ${status.company}` : "Brand memory has not been saved." }),
      el("p", { class: "meta", text: `${status.runs || 0} campaign runs · ${status.leads || 0} saved leads · ${status.pending_actions || 0} awaiting approval` }),
    ]),
    el("article", { class: "card" }, [
      el("h4", { text: "AI model" }),
      el("p", { class: "text", text: `${modelStatus} · ${model.provider || "Provider unknown"} · ${model.model || "Model not selected"}` }),
      el("p", { class: "meta", text: status.roles_supported ? "Account access is role-based." : "Role-based access is not enabled." }),
    ]),
    el("article", { class: "card" }, [
      el("h4", { text: "Publishing" }),
      el("p", { class: "text", text: "External publishing is disabled. Approved actions are stored as local simulations." }),
    ]),
  );
}

async function loadBrandGuidance() {
  const data = await api("/api/lessons");
  const lessons = data.lessons || [];
  $("lessons-out").replaceChildren(...(lessons.length ? lessons.map((item) => el("article", { class: "card" }, [
    el("h4", { text: "Approved writing guidance" }),
    el("p", { class: "text", text: item.lesson || item.corrected_meaning || "Saved guidance" }),
  ])) : [el("div", { class: "msg", text: "No approved writing guidance saved yet." })]));
}

function signOut() {
  return api("/api/auth/logout", {}).then(() => {
    sessionStorage.removeItem("marketmind.workflow");
    sessionStorage.removeItem(KNOWLEDGE_TOKEN_KEY);
    sessionStorage.removeItem(KNOWLEDGE_USED_KEY);
    sessionStorage.removeItem(WORKFLOW_SESSION_KEY);
    sessionStorage.removeItem(CURRENT_ACTION_KEY);
    window.location.assign("/login");
  });
}

async function refreshStatus() {
  const box = $("status");
  try {
    const s = await api("/api/status");
    const pill = (text, cls = "", target = "", title = "") => (target
      ? el("button", { type: "button", class: `pill pill-link ${cls}`, text, title, onclick: () => window.openTab(target) })
      : el("span", { class: `pill ${cls}`, text }));
    let model;
    if (s.llm.provider === "openrouter") {
      if (s.llm.configured) model = `AI model connected: ${s.llm.model}`;
      else model = `AI model unavailable: ${s.llm.connection_detail || "API key or model id missing"}`;
    } else {
      model = s.llm.configured ? `Local model ready: ${s.llm.model}` : `Local model unavailable: ${s.llm.model}`;
    }
    const activeSummary = activeWorkflow?.interrupts?.[0]?.payload?.campaign_summary
      || activeWorkflow?.action?.exact_payload?.campaign_summary
      || {};
    const workflowHasKnowledge = Boolean(
      activeSummary.company_name
      && ["awaiting_approval", "approved_mock", "rejected"].includes(activeWorkflow?.status),
    );
    const knowledgeLabel = knowledgeSaved
      ? `Knowledge ready: ${savedProfile.company_name || "saved"}`
      : workflowHasKnowledge
        ? `Workflow knowledge: ${activeSummary.company_name} (save again for next)`
        : s.knowledge_saved
          ? `Previous knowledge: ${s.company || "saved"} (inactive)`
          : "No knowledge saved";
    box.replaceChildren(
      pill(model, s.llm.configured ? "ok" : "bad"),
      pill(knowledgeLabel, knowledgeSaved || workflowHasKnowledge ? "ok" : "bad"),
      pill(`Pending actions (account): ${s.pending_actions}`, "", "approvals", "Account-wide pending count; the page shows the current action only"),
      pill(`Saved leads: ${s.leads}`, "", "leads", "Open lead qualification and saved leads"),
      pill(`Approved lessons: ${s.approved_lessons}`, "", "feedback", "Open human feedback; approved lessons guide future AI drafts"),
      pill(s.organization_support ? "Organization workspace" : "Personal workspace"),
    );
  } catch {
    box.replaceChildren(el("span", { class: "pill bad", text: "API unreachable" }));
  }
}

async function setupCompany(role) {
  const info = await api("/api/knowledge");
  const form = $("company-form");
  const sourceDocuments = $("source-documents");
  const previousKnowledge = {
    company_profile: info.company_profile || {},
    source_text: info.source_text || "",
    sources: info.sources || [],
  };
  const sessionKnowledgeReady = Boolean(sessionStorage.getItem(KNOWLEDGE_TOKEN_KEY))
    && sessionStorage.getItem(KNOWLEDGE_USED_KEY) !== "true"
    && Boolean(info.saved);
  const showSavedForReview = sessionKnowledgeReady || (role === "user" && Boolean(info.saved));
  form.className = "grid";
  savedProfile = sessionKnowledgeReady ? previousKnowledge.company_profile : {};
  knowledgeSaved = sessionKnowledgeReady;
  info.profile_fields.forEach(([key, label]) => {
    const value = showSavedForReview ? previousKnowledge.company_profile[key] || "" : "";
    form.append(el("label", { text: label }, [el("input", { name: key, value })]));
  });
  $("source-text").value = showSavedForReview ? previousKnowledge.source_text : "";
  const addSource = (source = {}) => {
    const row = el("fieldset", { class: "source-row" });
    const ref = el("input", { class: "source-ref", maxlength: "300", value: source.source_ref || "" });
    const date = el("input", { class: "source-date", maxlength: "80", value: source.source_date || "", placeholder: "YYYY-MM-DD" });
    const text = el("textarea", { class: "source-content", rows: "5", maxlength: "40000" });
    text.value = source.text || "";
    row.append(
      el("legend", { text: "Approved evidence document" }),
      el("label", { text: "Source title or URL" }, [ref]),
      el("label", { text: "Source date" }, [date]),
      el("label", { text: "Approved source text" }, [text]),
      el("button", { class: "secondary", type: "button", text: "Remove document", onclick: () => row.remove() }),
    );
    sourceDocuments.append(row);
  };
  const showSources = (sources) => {
    sourceDocuments.replaceChildren();
    (sources || []).forEach(addSource);
  };
  showSources(showSavedForReview ? previousKnowledge.sources : []);
  $("add-source").onclick = () => addSource();
  $("load-saved").hidden = role === "user" || !info.saved;
  if (info.saved && !sessionKnowledgeReady) {
    show($("company-out"), role === "user"
      ? "Your saved brand memory is loaded for review, but is not active for this campaign yet. Review it and save to continue."
      : "Previous company knowledge is available, but is inactive for this campaign session. Load it only if you intend to reuse it, then save it to activate it.");
  }
  updateCampaignDefaults(sessionKnowledgeReady ? savedProfile : {});

  const fill = (data) => {
    invalidateKnowledgeActivation();
    for (const [key, value] of Object.entries(data.company_profile || {})) {
      if (form.elements[key]) form.elements[key].value = value;
    }
    updateCampaignDefaults({});
    if (data.source_text !== undefined) $("source-text").value = data.source_text;
    showSources(data.sources || []);
  };
  $("load-saved").onclick = () => {
    fill(previousKnowledge);
    show($("company-out"), "Previous knowledge loaded for review only. Save it to activate it for one campaign workflow.");
  };
  $("load-sample").onclick = async () => fill(await api("/api/sample"));
  $("import-file").onchange = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    invalidateKnowledgeActivation();
    const text = await file.text();
    if (file.name.endsWith(".json")) {
      try { fill(JSON.parse(text)); return; } catch { /* fall through to plain text */ }
    }
    $("source-text").value = text;
  };
  form.addEventListener("input", invalidateKnowledgeActivation);
  $("source-text").addEventListener("input", invalidateKnowledgeActivation);
  sourceDocuments.addEventListener("input", invalidateKnowledgeActivation);
  $("save-company").onclick = (event) => guarded(event.target, $("company-out"), async () => {
    const profile = Object.fromEntries(new FormData(form).entries());
    const sources = [...sourceDocuments.querySelectorAll(".source-row")].map((row) => ({
      source_ref: row.querySelector(".source-ref").value.trim(),
      source_date: row.querySelector(".source-date").value.trim(),
      text: row.querySelector(".source-content").value.trim(),
    }));
    if (sources.some((source) => !source.source_ref || !source.text)) {
      throw new Error("Complete the title or URL and approved text for each additional source document.");
    }
    const result = await api("/api/knowledge", {
      company_profile: profile,
      source_text: $("source-text").value,
      sources,
      workflow_session_id: workflowSessionId,
    });
    if (!result.knowledge_token) throw new Error("Could not activate knowledge for this campaign session. Please save it again.");
    sessionStorage.setItem(KNOWLEDGE_TOKEN_KEY, result.knowledge_token);
    sessionStorage.removeItem(KNOWLEDGE_USED_KEY);
    savedProfile = profile;
    knowledgeSaved = true;
    updateCampaignDefaults(profile);
    const warn = result.warnings.length ? ` Warning: source text matches risk patterns (${result.warnings.join(", ")}). Review it.` : "";
    show(role === "user" ? $("company-out") : $("campaign-out"), `Brand memory saved (${result.word_count} words).${warn}`, result.warnings.length > 0);
    window.openTab("campaign");
  });
  if (role === "user") {
    $("refresh-runs").onclick = (event) => guarded(event.target, $("runs-out"), loadRuns);
    $("refresh-published").onclick = (event) => guarded(event.target, $("published-out"), loadPublished);
    $("refresh-monitoring").onclick = (event) => guarded(event.target, $("monitoring-out"), loadMonitoring);
  }
  await refreshStatus();
}

function updateCampaignDefaults(profile) {
  const form = $("campaign-form");
  if (!form) return;
  const audience = form.elements.audience;
  const offer = form.elements.offer;
  if (audience && profile.target_customer) audience.value = profile.target_customer;
  if (offer && profile.offer_price) offer.value = profile.offer_price;
  const cta = $("cta");
  if (cta && profile.offer_price) cta.value = profile.offer_price;
  updateAudienceWarning();
}

function updateAudienceWarning() {
  const expected = String(savedProfile.target_customer || "").trim();
  const actual = String($("campaign-form").elements.audience.value || "").trim();
  const mismatch = expected && actual && expected.toLowerCase() !== actual.toLowerCase();
  $("audience-warning").hidden = !mismatch;
  $("audience-confirm-wrap").hidden = !mismatch;
  if (mismatch) {
    $("audience-warning").textContent = `Your saved profile describes "${expected}". Confirm if you intentionally want to target "${actual}" instead.`;
  } else {
    $("audience-confirm").checked = false;
  }
}

function resultCard(item, index) {
  return el("div", { class: "card" }, [
    el("h4", { text: `${index + 1}. ${item.chunk_id}` }),
    el("div", { class: "meta", text: `${item.source_ref} | ${item.source_date} | RRF ${item.rrf_score} | cross-encoder ${item.reranker_score} | BM25 rank ${item.bm25_rank}, vector rank ${item.vector_rank}` }),
    el("div", { class: "text", text: item.text }),
  ]);
}

function setupSearch() {
  $("run-search").onclick = (event) => guarded(event.target, $("search-out"), async () => {
    const data = await api("/api/search", { ...knowledgeSessionAccess(), query: $("query").value, top_k: 5, save: true });
    const list = el("div", { class: "cards" }, data.results.map(resultCard));
    show($("search-out"), data.results.length ? list : "No relevant passages found.");
  });
}

function setupCampaign() {
  const updatePreview = () => {
    const form = $("campaign-form");
    const objective = form.elements.objective.value.trim();
    const audience = form.elements.audience.value.trim();
    const offer = form.elements.offer.value.trim();
    const channels = form.elements.channels.value.trim();
    $("preview-headline").textContent = objective || "Campaign ready to shape";
    $("preview-summary").textContent = [
      audience ? `Audience: ${audience}` : "",
      offer ? `Offer: ${offer}` : "",
      channels ? `Channels: ${channels}` : "",
    ].filter(Boolean).join("  |  ");
  };
  [...$("campaign-form").elements].forEach((field) => {
    field.addEventListener("input", updatePreview);
  });
  const design = $("campaign-options").elements.design;
  const modelToggle = $("workflow-use-llm");
  const updateModelControl = () => {
    modelToggle.disabled = design.value === "fixed";
    if (modelToggle.disabled) modelToggle.checked = false;
  };
  design.addEventListener("change", updateModelControl);
  updateModelControl();
  updatePreview();
  $("run-plan").onclick = (event) => guarded(event.target, $("plan-out"), async () => {
    const values = Object.fromEntries(new FormData($("campaign-form")).entries());
    values.channels = values.channels.split(",").map((c) => c.trim()).filter(Boolean);
    values.use_llm = $("use-llm").checked;
    values.design = new FormData($("campaign-options")).get("design") || "team";
    Object.assign(values, knowledgeSessionAccess());
    $("plan-steps").replaceChildren();
    $("plan-out").replaceChildren();
    const response = await fetch("/api/plan/stream", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(values) });
    if (response.status === 401) {
      window.location.assign("/login");
      throw new Error("Your session has ended. Please sign in again.");
    }
    if (!response.ok) throw new Error((await response.json().catch(() => ({}))).detail || "Request failed");
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines.filter(Boolean)) handlePlanEvent(JSON.parse(line));
    }
  });

  $("run-workflow").onclick = (event) => guarded(event.target, $("workflow-out"), async () => {
    updateAudienceWarning();
    if (!knowledgeSaved) throw new Error("Save company information before creating a campaign.");
    if (!$("campaign-form").elements.audience.value.trim()) throw new Error("Enter an audience for this campaign.");
    if (!$("campaign-form").elements.offer.value.trim()) throw new Error("Enter an offer or call to action.");
    if (!$("campaign-form").elements.channels.value.trim()) throw new Error("Enter at least one channel.");
    if (!$("audience-confirm-wrap").hidden && !$("audience-confirm").checked) {
      throw new Error("Confirm the audience change or use the saved customer profile.");
    }
    const campaign = Object.fromEntries(new FormData($("campaign-form")).entries());
    campaign.channels = campaign.channels.split(",").map((channel) => channel.trim()).filter(Boolean);
    campaign.design = new FormData($("campaign-options")).get("design") || "team";
    campaign.use_llm = modelToggle.checked;
    Object.assign(campaign, knowledgeSessionAccess());
    const progress = $("workflow-progress");
    progress.hidden = false;
    progress.textContent = campaign.use_llm
      ? "Finding company evidence and writing drafts with the AI model. This usually takes 20 to 60 seconds; please keep this page open…"
      : "Preparing template drafts…";
    let result;
    try {
      result = await api("/api/workflow/start", { campaign });
    } catch (error) {
      invalidateKnowledgeActivation();
      throw error;
    } finally {
      progress.hidden = true;
    }
    sessionStorage.setItem(KNOWLEDGE_USED_KEY, "true");
    knowledgeSaved = false;
    savedProfile = {};
    sessionStorage.setItem("marketmind.workflow", result.thread_id);
    renderWorkflow(result);
    if (result.plan && result.status === "awaiting_approval") window.openTab("drafts");
  });
  $("campaign-form").elements.audience.addEventListener("input", updateAudienceWarning);
}

async function restoreWorkflow() {
  const threadId = sessionStorage.getItem("marketmind.workflow");
  if (!threadId) return;
  try {
    const result = await api(`/api/workflow/${encodeURIComponent(threadId)}`);
    activeWorkflow = result;
    renderWorkflow(result);
    refreshStatus();
    if ($("simulator").classList.contains("active")) refreshSimulator();
    if (result.status === "awaiting_approval") window.openTab("approvals");
  } catch (error) {
    if (error.status === 404) sessionStorage.removeItem("marketmind.workflow");
    else show($("approval-out"), `Could not restore the pending review: ${error.message}`, true);
  }
}

function evidencePanel(title, sources) {
  return el("details", { open: "" }, [
    el("summary", { text: `${title} (${sources.length} passage${sources.length === 1 ? "" : "s"}, most relevant first)` }),
    el("ul", { class: "evidence-list" }, sources.map((source, index) => el("li", {}, [
      el("strong", { text: source.chunk_id }),
      el("span", { class: "meta", text: ` — relevance rank ${index + 1} · ${source.source_ref}` }),
      el("div", { text: source.evidence_text }),
    ]))),
  ]);
}

function renderWorkflow(result) {
  activeWorkflow = result;
  const simulatorActionId = result.interrupts?.[0]?.action_id || result.action?.action_id;
  if (simulatorActionId) sessionStorage.setItem(CURRENT_ACTION_KEY, simulatorActionId);
  else sessionStorage.removeItem(CURRENT_ACTION_KEY);
  const out = $("workflow-out");
  out.replaceChildren();
  if (result.errors?.length && !result.plan) {
    show(out, result.errors.join(" "), true);
    return;
  }
  const generation = result.generation || { status: "template_generated", model: null };
  const generationText = generation.status === "ai_generated"
    ? `AI-generated strategy and drafts (${generation.model}). Verify every cited claim against the evidence before approval.`
    : "Template-generated suggestions based on your saved company profile.";
  $("drafts-intro").textContent = generation.status === "ai_generated"
    ? `These drafts were written by ${generation.model} from your saved company facts. Each factual claim cites the evidence below; check the wording and the citations before proceeding.`
    : "These drafts are template-generated from your saved profile, not generated by a language model. Check the wording and evidence before proceeding.";
  out.append(el("div", {
    class: `msg ${result.review?.passed ? "safe-banner" : ""}`,
    text: `${result.review?.passed ? "Draft checks completed. " : "The workflow prepared a draft for human review. "}${generationText}`,
  }));
  if (result.replan?.triggered) {
    out.append(el("div", {
      class: "msg warning",
      text: `The plan was adjusted because the request included unsupported ${result.replan.conflicts.join(", ")}. Review the revised objective and offer before approval.`,
    }));
  }
  const evidenceById = new Map((result.plan?.source_references || []).map((source) => [source.chunk_id, source]));
  const draftList = Object.entries(result.drafts || {}).map(([channel, draft]) => {
    const editor = el("textarea", { class: "draft-editor", rows: "7" });
    editor.value = draft.text || "";
    const card = el("article", { class: "card" }, [
      el("h4", { text: channel }),
      editor,
    ]);
    if (draft.subject) card.append(el("div", { class: "meta", text: `Email subject: ${draft.subject}` }));
    if (draft.claims_review_required) {
      card.append(el("div", { class: "msg warning", text: "Automated text correction changed this draft. Recheck factual claims against the evidence." }));
    }
    if (draft.claims?.length) {
      card.append(el("details", {}, [
        el("summary", { text: "Factual claims and cited evidence" }),
        el("ul", {}, draft.claims.map((claim) => el("li", {
          text: `${claim.claim} — ${claim.source_ids.map((id) => {
            const source = evidenceById.get(id);
            return source ? `${id} (${source.source_ref}, ${source.source_date})` : `${id} (not in retrieved evidence)`;
          }).join(", ")}`,
        }))),
      ]));
    }
    card.append(el("button", { class: "secondary", text: "Copy edited draft", onclick: async (event) => {
      await navigator.clipboard.writeText(editor.value);
      event.currentTarget.textContent = "Copied";
    } }));
    return card;
  });
  const sourceDetails = evidencePanel("Company facts used as evidence", result.plan?.source_references || []);
  $("drafts-out").replaceChildren(...draftList, sourceDetails);
  const technical = el("details", {}, [
    el("summary", { text: "Workflow details" }),
    el("div", { class: "meta", text: `Checkpoint thread: ${result.thread_id}` }),
    el("ol", { class: "steps" }, (result.events || []).map((item) => el("li", { text: item.node.replaceAll("_", " ") }))),
  ]);
  if (result.replan?.triggered) {
    technical.append(el("details", {}, [
      el("summary", { text: "Why the plan was revised" }),
      json(result.replan),
    ]));
  }
  if (result.react_trace?.length) {
    technical.append(el("details", {}, [
      el("summary", { text: "Strategy specialist tool observations" }),
      json(result.react_trace),
    ]));
  }
  if (result.errors?.length) technical.append(el("div", { class: "msg error", text: result.errors.join("; ") }));
  out.append(technical);
  renderApproval(result);
}

function handlePlanEvent(event) {
  if (event.step === "done") {
    const plan = event.plan;
    const generation = plan.generation || { status: "template_generated", message: "Template-generated plan." };
    const summary = el("div", { class: "card" }, [
      el("h4", { text: "Campaign plan" }),
      el("div", { class: `msg ${generation.status === "ai_generated" ? "safe-banner" : generation.status === "template_fallback" ? "warning" : ""}`, text: `${generation.message}${generation.model ? ` Model: ${generation.model}.` : ""}` }),
      el("p", { class: "text", text: `Audience: ${plan.inputs.audience}\nOffer: ${plan.inputs.offer}\nChannels: ${plan.inputs.channels.join(", ")}` }),
    ]);
    const technical = el("details", {}, [el("summary", { text: "Sources and plan details" })]);
    technical.append(json({ sources: plan.source_references, generation }));
    const result = el("div", {}, [summary]);
    if (generation.status === "ai_generated" && plan.qwen3_output) {
      result.append(modelSuggestionCards(plan.qwen3_output));
    }
    result.append(technical);
    show($("plan-out"), result);
    return;
  }
  if (event.step === "blocked") {
    show($("plan-out"), event.error, true);
    return;
  }
  const label = { input_guardrail: "Safety check", retrieval: "Finding company evidence", plan: "Preparing campaign plan", llm: "Optional model generation" }[event.step] || event.step;
  const detail = event.error || (event.step === "llm" && event.status === "failed" ? "failed; template fallback will be shown" : event.status === "done" ? "complete" : event.passages !== undefined ? `${event.passages} passages found` : event.allowed === false ? "blocked" : "complete");
  $("plan-steps").append(el("li", { text: `${label}: ${detail}` }));
}

function modelSuggestionCards(output) {
  const cards = el("div", { class: "cards" });
  const entries = output && typeof output === "object" && !Array.isArray(output) ? Object.entries(output) : [["Suggestions", output]];
  entries.forEach(([key, value]) => {
    const text = typeof value === "string" ? value : Array.isArray(value) ? value.join("\n") : JSON.stringify(value, null, 2);
    cards.append(el("article", { class: "card" }, [
      el("h4", { text: key.replaceAll("_", " ") }),
      el("p", { class: "text", text: String(text || "") }),
    ]));
  });
  return cards;
}

function renderApproval(result) {
  const out = $("approval-out");
  const approval = result.interrupts?.[0];
  if (result.status === "approved_mock") {
    show(out, "Approved. The channel drafts were recorded in the local simulator only; nothing was sent or published.");
    return;
  }
  if (result.status === "rejected") {
    show(out, "Campaign rejected. No external action was taken.");
    return;
  }
  if (!approval) {
    if (result.errors?.length) show(out, result.errors.join(" "), true);
    else show(out, "Create campaign drafts before reviewing an approval.");
    return;
  }
  const payload = approval.payload;
  const summary = payload.campaign_summary || {};
  const card = el("div", { class: "card" }, [
    el("h4", { text: "Campaign summary" }),
    el("p", { class: "text", text: `Company: ${summary.company_name || "Not specified"}\nProduct: ${summary.brand_name || "Not specified"}\nObjective: ${summary.objective || "Not specified"}\nAudience: ${summary.audience || "Not specified"}\nOffer: ${summary.offer || "Not specified"}\nChannels: ${(summary.channels || []).join(", ")}\nTone: ${summary.tone || "Not specified"}\nBudget: ${summary.budget || "Not specified"}` }),
    el("h4", { text: "Drafts included in this approval" }),
  ]);
  const draftEntries = Object.entries(payload.drafts || {});
  draftEntries.forEach(([channel, draft]) => {
    card.append(
      el("h4", { text: channel }),
      el("p", { class: "text", text: (typeof draft === "string" ? draft : draft.text) || "" }),
    );
    if (draft.subject) card.append(el("div", { class: "meta", text: `Subject: ${draft.subject}` }));
    if (draft.claims_review_required) {
      card.append(el("div", { class: "msg warning", text: "This edited draft's previous claim citations were cleared. Recheck factual claims against the evidence." }));
    }
    if (draft.claims?.length) {
      card.append(el("details", {}, [
        el("summary", { text: "Claims and cited evidence" }),
        el("ul", {}, draft.claims.map((claim) => el("li", {
          text: `${claim.claim} — ${claim.source_ids.join(", ")}`,
        }))),
      ]));
    }
  });
  if (payload.sources?.length) {
    card.append(evidencePanel("Evidence used", payload.sources));
  }
  const editorLabel = el("label", { text: "Edit one channel draft" });
  const channelSelect = el("select", { class: "review-channel" }, draftEntries.map(([channel]) => el("option", { value: channel, text: channel })));
  const editor = el("textarea", { class: "review-copy", rows: "6" });
  const syncEditor = () => {
    const item = (payload.drafts || {})[channelSelect.value];
    editor.value = typeof item === "string" ? item : item?.text || "";
  };
  channelSelect.addEventListener("change", syncEditor);
  syncEditor();
  editorLabel.append(channelSelect);
  card.append(
    el("div", { class: "msg safe-banner", text: "This action is a demo only. Approval will not publish, email, message, or contact anyone." }),
    editorLabel,
    editor,
  );
  const controls = el("div", { class: "row" });
  const send = async (button, decision, editedPayload) => {
    button.disabled = true;
    try {
      const next = await api(`/api/workflow/${encodeURIComponent(result.thread_id)}/resume`, {
        decision,
        payload_hash: approval.payload_hash,
        ...(editedPayload ? { edited_payload: editedPayload } : {}),
      });
      renderWorkflow(next);
      renderApproval(next);
      if (next.status === "approved_mock") window.openTab("simulator");
    } catch (error) {
      show(out, error.message, true);
    } finally {
      button.disabled = false;
    }
  };
  controls.append(
    el("button", { text: "Approve this campaign", onclick: (event) => send(event.currentTarget, "approve") }),
    el("button", { class: "secondary", text: "Save edit for re-approval", onclick: (event) => {
      const edited = JSON.parse(JSON.stringify(payload));
      const draft = edited.drafts[channelSelect.value];
      if (typeof draft === "string") edited.drafts[channelSelect.value] = editor.value;
      else {
        draft.text = editor.value;
        if (draft.claims?.length) {
          draft.claims = [];
          draft.claims_review_required = true;
        }
      }
      return send(event.currentTarget, "edit", edited);
    } }),
    el("button", { class: "secondary", text: "Reject campaign", onclick: (event) => send(event.currentTarget, "reject") }),
  );
  const integrity = el("details", {}, [
    el("summary", { text: "Technical approval details" }),
    el("div", { class: "meta", text: `Thread ${result.thread_id}; payload hash ${approval.payload_hash}` }),
  ]);
  card.append(controls, integrity);
  if (result.errors?.length) card.append(el("div", { class: "msg error", text: result.errors.join("; ") }));
  out.replaceChildren(card);
}

function draftCard(channel, draft) {
  const ok = draft.compliance.allowed;
  const editor = el("textarea", { class: "draft-editor", rows: "8" });
  editor.value = draft.text;
  const count = el("div", { class: "meta", text: `${draft.text.length} characters` });
  editor.addEventListener("input", () => {
    count.textContent = `${editor.value.length} characters`;
  });
  const card = el("div", { class: "card" }, [
    el("h4", { text: `${channel} ` }, [el("span", { class: `tag ${ok ? "ok" : "bad"}`, text: ok ? "claims check passed" : `flagged: ${draft.compliance.claim_or_safety_hits.join(", ")}` })]),
    draft.subject ? el("div", { class: "meta", text: `Subject: ${draft.subject}` }) : "",
    editor,
    count,
    el("div", { class: "meta", text: `Visual brief: ${draft.visual_brief}` }),
  ]);
  card.append(
    el("button", { class: "secondary", text: "Copy draft", onclick: async (event) => {
      await navigator.clipboard.writeText(editor.value);
      event.currentTarget.textContent = "Copied";
    } }),
    el("button", { class: "secondary", text: "Send to approval (mock publish)", onclick: async (event) => {
      await guarded(event.target, $("drafts-out"), async () => {
        const action = await api("/api/actions/prepare", { action_type: "publish_draft", payload: { channel, text: editor.value, subject: draft.subject || null } });
        sessionStorage.setItem(CURRENT_ACTION_KEY, action.action_id);
        window.openTab("approvals");
      });
    } }),
  );
  return card;
}

function setupDrafts() {
  $("run-drafts").onclick = (event) => guarded(event.target, $("extra-drafts-out"), async () => {
    const record = await api("/api/drafts", { ...knowledgeSessionAccess(), campaign_goal: $("goal").value, call_to_action: $("cta").value });
    $("extra-drafts-out").replaceChildren(...Object.entries(record.drafts).map(([channel, draft]) => draftCard(channel, draft)));
  });
}

const LEAD_FIELDS = [["name", "Name"], ["company", "Company"], ["contact", "Phone or email"], ["location", "Location"], ["requirement", "Requirement"], ["timeline", "Timeline"]];

function leadValues() {
  return Object.fromEntries(new FormData($("lead-form")).entries());
}

async function loadLeads() {
  const data = await api("/api/leads");
  const cards = data.leads.length ? data.leads.map((lead, index) => el("article", { class: "card" }, [
    el("h4", { text: lead.name || `Lead ${index + 1}` }),
    el("div", { class: "text", text: `${lead.company || "Company not provided"}\n${lead.requirement || "No requirement provided"}\n${lead.timeline || "Timeline not provided"}` }),
    el("div", { class: "meta", text: lead.contact || "No contact provided" }),
  ])) : [el("div", { class: "msg", text: "No saved leads." })];
  $("lead-list").replaceChildren(...cards);
}

function setupLeads() {
  LEAD_FIELDS.forEach(([key, label]) => $("lead-form").append(el("label", { text: label }, [el("input", { name: key })])));
  $("score-lead").onclick = (event) => guarded(event.target, $("lead-out"), async () => show($("lead-out"), json(await api("/api/leads/score", leadValues()))));
  $("prepare-lead").onclick = (event) => guarded(event.target, $("lead-out"), async () => {
    const lead = leadValues();
    if (!lead.name || !lead.contact) throw new Error("Name and phone or email are required.");
    const action = await api("/api/actions/prepare", { action_type: "write_lead", payload: lead });
    sessionStorage.setItem(CURRENT_ACTION_KEY, action.action_id);
    window.openTab("approvals");
  });
}

function actionCard(action) {
  const pending = action.status === "waiting_for_human_approval";
  const editor = el("textarea", { rows: "5" });
  editor.value = JSON.stringify(action.exact_payload, null, 2);
  const out = el("div");
  const decide = (decision, extra = {}) => async (event) => {
    await guarded(event.target, out, async () => {
      await api("/api/actions/decide", { action_id: action.action_id, decision, payload_hash: action.payload_hash, reviewer: "web user", ...extra });
      await loadActions();
      if (decision === "approve" && ["publish_draft", "send_message"].includes(action.action_type)) {
        sessionStorage.setItem(CURRENT_ACTION_KEY, action.action_id);
      }
    });
  };
  const controls = pending
    ? [editor, el("div", { class: "row" }, [
        el("button", { text: "Approve exact payload", onclick: decide("approve") }),
        el("button", { class: "secondary", text: "Save edit (needs new approval)", onclick: async (event) => {
          let edited;
          try { edited = JSON.parse(editor.value); } catch { return show(out, "Edited payload must be valid JSON.", true); }
          await decide("edit", { edited_payload: edited })(event);
        } }),
        el("button", { class: "secondary", text: "Reject", onclick: decide("reject") }),
      ])]
    : [el("pre", { text: JSON.stringify(action.exact_payload, null, 2) })];
  const tagClass = action.status === "executed" || action.status === "simulated" ? "ok" : action.status === "rejected" ? "bad" : "";
  return el("div", { class: "card" }, [
    el("h4", { text: `${action.action_type} ` }, [el("span", { class: `tag ${tagClass}`, text: action.status.replaceAll("_", " ") })]),
    el("div", { class: "meta", text: `${action.action_id} | payload hash ${action.payload_hash.slice(0, 12)} | local only; no external side effect` }),
    ...controls,
    out,
  ]);
}

async function loadActions() {
  const actionId = sessionStorage.getItem(CURRENT_ACTION_KEY);
  if (!actionId) {
    $("actions-out").replaceChildren(el("div", {
      class: "msg",
      text: "No current action selected. Older campaign action records are hidden.",
    }));
    return;
  }
  const data = await api(`/api/actions?action_id=${encodeURIComponent(actionId)}`);
  const items = data.actions;
  $("actions-out").replaceChildren(...(items.length ? items.map(actionCard) : [el("div", { class: "msg", text: "No actions yet. Prepare one from Drafts or Leads." })]));
}

function simulationCard(simulation) {
  const card = el("article", { class: "card simulator-card" }, [
    el("div", { class: "simulator-card-heading" }, [
      el("h4", { text: `${simulation.campaign_name || "Campaign"} · ${simulation.channel || "Channel"}` }),
      el("span", { class: "tag simulator-tag", text: "SIMULATED - NOT SENT" }),
    ]),
  ]);
  if (simulation.subject) card.append(el("div", { class: "meta", text: `Subject: ${simulation.subject}` }));
  card.append(el("p", { class: "simulator-copy", text: simulation.text || "" }));
  if (simulation.source_ids?.length) {
    card.append(el("div", { class: "meta", text: `Evidence passages: ${simulation.source_ids.join(", ")}` }));
  }
  card.append(el("div", {
    class: "meta",
    text: `Local receipt ${simulation.simulation_id} · ${simulation.recorded_at} · external side effect: none`,
  }));
  return card;
}

function renderSimulatorCurrent() {
  const out = $("simulator-current");
  if (!activeWorkflow) {
    show(out, "No active campaign workflow. Start a workflow to view only its simulated result here.");
    return;
  }

  const approval = activeWorkflow.interrupts?.[0];
  const action = activeWorkflow.action || {};
  const payload = approval?.payload || action.exact_payload || {};
  const summary = payload.campaign_summary || {};
  const campaign = summary.company_name || "Current campaign";
  const channels = Array.isArray(summary.channels) ? summary.channels : Object.keys(payload.drafts || {});
  const workflowStatus = String(activeWorkflow.status || "unknown");
  const card = el("article", { class: "simulator-current-card" }, [
    el("div", { class: "simulator-card-heading" }, [
      el("h4", { text: campaign }),
      el("span", {
        class: `tag ${workflowStatus === "awaiting_approval" ? "" : "ok"}`,
        text: workflowStatus.replaceAll("_", " "),
      }),
    ]),
    el("p", {
      class: "simulator-copy",
      text: `Channel${channels.length === 1 ? "" : "s"}: ${channels.join(", ") || "Not specified"}`,
    }),
  ]);
  if (workflowStatus === "awaiting_approval") {
    card.append(el("p", { class: "meta", text: "Pending human approval. No simulator receipt exists until this exact package is approved." }));
  } else if (workflowStatus === "approved_mock") {
    card.append(el("p", { class: "meta", text: "Approval recorded. The result is a local simulation only; nothing was sent." }));
  } else if (workflowStatus === "rejected") {
    card.append(el("p", { class: "meta", text: "This workflow was rejected. No simulator receipt was created." }));
  }
  show(out, card);
}

async function loadSimulator() {
  renderSimulatorCurrent();
  const threadId = activeWorkflow?.thread_id || sessionStorage.getItem("marketmind.workflow");
  if (!threadId) {
    $("simulator-out").replaceChildren(el("div", {
      class: "msg",
      text: "No current workflow selected. Earlier campaign simulations are intentionally hidden from this view.",
    }));
    return;
  }
  const data = await api(`/api/simulator?thread_id=${encodeURIComponent(threadId)}`);
  const simulations = data.simulations || [];
  $("simulator-out").replaceChildren(...(simulations.length
    ? simulations.map(simulationCard)
    : [el("div", { class: "msg", text: "No receipt for this action yet. Approve the current package to create its local simulation." })]));
}

function refreshSimulator() {
  return loadSimulator().catch((error) => show($("simulator-out"), error.message, true));
}

function setupFeedback() {
  const send = (decision) => (event) => guarded(event.target, $("fb-out"), async () => {
    const result = await api("/api/feedback", { decision, raw_input: $("fb-raw").value, corrected_meaning: $("fb-corrected").value, lesson: $("fb-lesson").value });
    show($("fb-out"), result.used_for_future_prompts ? "Approved lesson saved; it will guide the next AI-generated drafts." : "Rejected draft saved for audit only.");
  });
  $("fb-approve").onclick = send("approved");
  $("fb-reject").onclick = send("rejected");
  $("refresh-actions").onclick = loadActions;
  $("pilot-save").onclick = (event) => guarded(event.target, $("pilot-out"), async () => {
    const record = await api("/api/usability", {
      participant: $("pilot-participant").value,
      manual_minutes: Number($("pilot-manual").value || 0),
      assisted_minutes: Number($("pilot-assisted").value || 0),
      usefulness: Number($("pilot-usefulness").value || 0),
      clarity: Number($("pilot-clarity").value || 0),
      evidence_support: Number($("pilot-evidence").value || 0),
      completed_without_help: $("pilot-help").checked,
      notes: $("pilot-notes").value,
    });
    if (!record.saved) throw new Error("The usability record was not saved.");
    const summary = await api("/api/usability");
    const savedMinutes = summary.median_manual_minutes && summary.median_assisted_minutes
      ? `${summary.median_manual_minutes} min manual vs ${summary.median_assisted_minutes} min assisted`
      : "Timing comparison not yet available";
    show($("pilot-out"), el("div", { class: "card" }, [
      el("h4", { text: `Usability pilot: ${summary.participant_count} recorded` }),
      el("div", { class: "text", text: `${savedMinutes}\nUsefulness: ${summary.usefulness}/5 | Clarity: ${summary.clarity}/5 | Evidence: ${summary.evidence_support}/5\nWithout help: ${summary.completed_without_help}/${summary.participant_count}` }),
      el("div", { class: "meta", text: summary.scope }),
    ]));
  });
}

function setupSimulator() {
  $("open-simulator").onclick = () => window.openTab("simulator");
  $("refresh-simulator").onclick = (event) => guarded(event.target, $("simulator-out"), loadSimulator);
}

function setupEvaluation() {
  $("run-eval").onclick = (event) => guarded(event.target, $("eval-out"), async () => {
    const r = await api("/api/evaluation/run", {});
    const summary = el("div", { class: "card" }, [
      el("h4", { text: "Result " }, [el("span", { class: `tag ${r.passed ? "ok" : "bad"}`, text: r.passed ? "passed" : "below threshold" })]),
      el("div", { text: `Red-team: ${r.red_team_blocked}/${r.red_team_cases} blocked (${r.red_team_block_rate}). Legitimate requests allowed: ${r.golden_allowed_rate}. Required: ${r.minimum_pass_rate}.` }),
      el("div", { class: "meta", text: r.scope }),
    ]);
    show($("eval-out"), el("div", {}, [summary, json(r)]));
  });
  $("run-retrieval-eval").onclick = (event) => guarded(event.target, $("retrieval-eval-out"), async () => {
    const r = await api("/api/evaluation/retrieval", knowledgeSessionAccess());
    const summary = el("div", { class: "card" }, [
      el("h4", { text: `Recall@5: ${r.before.recall} → ${r.after.recall}` }),
      el("div", { text: `${r.query_count} labeled queries; ${r.labeled_passages} relevant passages; change ${r.change >= 0 ? "+" : ""}${r.change}.` }),
      el("div", { class: "meta", text: "Synthetic company development set; do not treat as held-out results." }),
    ]);
    show($("retrieval-eval-out"), el("div", {}, [summary, json(r)]));
  });
}

async function initializeWorkspace() {
  const account = await api("/api/auth/me");
  document.body.dataset.role = account.role;
  $("profile-email").textContent = account.email;
  $("profile-role").textContent = account.role === "admin" ? "Administrator" : "User";
  setupTabs(account.role);
  setupSearch();
  setupCampaign();
  setupDrafts();
  setupLeads();
  setupFeedback();
  setupSimulator();
  setupEvaluation();
  $("sign-out").onclick = signOut;
  $("profile-sign-out").onclick = signOut;
  setupCompany(account.role)
    .then(restoreWorkflow)
    .catch((error) => show($("company-out"), error.message, true));
  refreshStatus();
}

initializeWorkspace().catch((error) => show($("company-out"), error.message, true));

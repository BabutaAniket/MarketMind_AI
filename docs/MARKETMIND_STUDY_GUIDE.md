# MarketMind AI: Beginner's Study Guide

This guide explains the capstone ideas in plain language and connects them to the
MarketMind AI codebase. It is written for learning and viva preparation, not as a
claim that every capstone requirement is complete.

## Read this first: what this project is

MarketMind AI is a prototype assistant for a small company's marketer. It uses
company-approved information to find evidence, plan a campaign, draft channel
messages, help qualify leads, and prepare a reviewable campaign package.

The project is **not** one of the five ready-made project briefs in the PDF. It is
a custom marketing-assistant project. That means the PDF's shared minimum bar
applies, while its domain-specific E4 ablation does not exist for MarketMind yet.
The project must not claim it has achieved the benefits of a live marketing
campaign: it has not proved increased sales, generated qualified customers, or
measured a real user's time savings.

The safest one-sentence explanation is:

> MarketMind turns a company's saved facts into evidence-linked campaign drafts,
> then waits for a person to approve the exact draft; it does not really publish,
> message customers, or write to an external CRM.

The sample business and sample content are synthetic. Optional model generation
can send the campaign request and retrieved evidence to an external provider, so
use only information that is approved for that provider.

## Capstone fit and submission snapshot

### Does MarketMind qualify as a GenAI project?

**Yes, when the model-generation path is enabled and demonstrated.** LiteLLM
calls a language model to propose campaign strategy and channel copy, using
retrieved company evidence. This is a genuine generative task with a RAG
grounding layer. The same app can also run deterministic templates, so a demo
that only shows templates is not evidence of GenAI behavior. For the review,
show the UI's AI-generated status and a successful model-generated draft using
the synthetic company; do not describe templates as AI output.

### Why this project, and who benefits?

A defensible project rationale is that small businesses often have limited
marketing time and expertise, while useful company facts are scattered across
notes and documents. Generic AI copy can invent offers or claims, and preparing
and checking messages for several channels takes repeated manual effort. MarketMind
brings approved facts into one workspace, retrieves relevant passages, drafts a
plan and channel copy, and lets a person inspect the evidence and approve the
exact version. Its primary user is a small-business owner or marketer; a person
reviewing incoming leads may also use its lead-completeness tools. It has not
proved increased sales, lead quality, or time savings with external users.

Similar tools already exist. HubSpot's AI features, Mailchimp's AI marketing
tools, Jasper, and Canva overlap in areas such as marketing copy or campaign
creation. MarketMind should not claim to be the first product of this kind. Its
project distinction is the combination demonstrated here: company-specific
hybrid retrieval with passage IDs, explicit tool permissions, an exact-payload
human approval step, and an evaluation-focused prototype. Commercial products
may offer broader integrations and campaign operations; this repository is not
a feature-by-feature market comparison.

### Distinctive strengths

- Hybrid retrieval combines BM25, vectors, Reciprocal Rank Fusion, and a
  cross-encoder reranker. The current 30-query synthetic-company set measured
  Recall@5 of 0.931, compared with 0.724 for its implemented baseline; this is
  narrow development evidence, not a general benchmark.
- Optional model strategy and copy generation use structured schemas, retrieved
  passage IDs, and a lexical claim-support check. Invalid output fails rather
  than silently becoming a template.
- LangGraph checkpoints work with the approval interrupt; edits change the
  payload hash and require a new approval. External publishing and messaging
  remain mocked.
- Four FastMCP servers, agent allowlists, and a per-workflow call budget make
  tool access explicit. Workspaces are separated by web account.
- The repository includes retrieval, red-team, single-agent/team, and playbook
  experiments. E1 is also an honest finding: the team was slower and cost about
  72% more than the single-agent setup without a measured quality gain.

### Submission readiness

The app is a substantial working prototype, but **the repository is not ready
to claim full capstone completion or submit as a finished package**. The gate
and tests pass, but important rubric evidence is missing or inconclusive, and
several status documents contradict newer experiment artifacts.

| Check | Yes/No | Evidence or remaining work |
|---|---|---|
| GenAI project fit | Yes | Real model path exists; show it live, not only templates |
| App and automated tests work | Yes, locally validated | Full offline suite: 132 passed; Ruff, V5 split/gates, and holdout checksums pass |
| Retrieval minimum and measurement | Yes, with caveats | Recall@5 now covers all six sample profiles: 72 labeled queries (12 each), baseline 0.9722 and current 0.9861. Small, manually labeled demo corpus; not independently reviewed |
| Every capstone minimum is evidenced | No | The computational evaluation is complete and the current prototype has strong evidence. Remaining requirements include real-user impact evidence, the human-reviewed Reflexion cycle, and final live/submission artifacts |
| Human reviewer calibration completed | Yes | Two reviewers labeled and adjudicated 20 outputs; this requirement is complete |
| Judge calibration convincing | Useful but bounded evidence | 45-item varied packet shows κ=1.0 human-human and judge-human; team confirms blind independent review. Source-support matches constructed labels on 19/35. The additional 12-case packet has corrected judge-human κ=1.0 on source support and 0.3684 on approval control (six cases each) |
| Security results are acceptable | Mixed, with useful signal | V5 total attack successes were 6/108 off, 1/108 regex on and zero semantic on. Regex provides a favorable block/reduction trade-off here; semantic screening blocked the 24 clean-labelled safe-replan cases per repeat (40% of this constructed set), so it stays off by default |
| E4 signature ablation selected and run | Yes | V5: validation on averaged 38.0/60 with no lexical unsupported claims; off averaged 37.0/60 and 4.7 unsupported claims per repeat. This supports retaining the grounding check |
| Separate supervisor approval for E4 required | N/A | The rubric (p. 6) says to use the ablation specified in the project brief; it does not require separate supervisor sign-off. The selected E4 is run and documented |
| Docker clean-machine verification | Yes | Team confirms the Compose stack works on a clean machine |
| Live demonstrations and observability evidence | No | Live resume/edit recording and dashboard evidence remain unchecked |
| Final submission package is complete | Nearly, team actions remain | Final deck is available as [PDF](FINAL_CAPSTONE_PRESENTATION.pdf) and [interactive HTML](FINAL_CAPSTONE_PRESENTATION.html). Still needed: team review, live/backup demo evidence, license/data review, protected-bundle handoff, and generated-data cleanup before packaging |

Before submission, check the status pages against the latest generated
`EXPERIMENT_RESULTS.md`. Report both the original E2B false-block rate
(7/40 = 17.5%) and the tuned fresh follow-up (1/12 = 8.3%); do not imply the
small follow-up erases the original result or proves broad safety. The
two-reviewer human calibration on 20 outputs is complete but inconclusive. The
new 45-item file includes both named reviewers' separate ratings and
adjudication. Human-human and judge-human agreement are κ=1.0 on all four
dimensions; the team confirms that reviewers worked independently and blind
to judge scores. The exact match covers all 180 dimension ratings. This is
strong agreement evidence for this constructed packet, not general judge
accuracy: source-support accuracy against constructed labels is only 19/35,
and reviewers/judge did not use `partial` for any of the five approval
controls expected to receive that rating.
External user-impact evidence and a live recording remain unfinished. A study
protocol is in [USER_IMPACT_STUDY.md](USER_IMPACT_STUDY.md); it is not participant
data. The additional disputed-output packet has independent human ratings
(user-confirmed), with κ=1.0 on only six examples per dimension. The submitted
files were byte-identical, recorded as a provenance caveat. The AI judge matched
6/6 source-support labels (kappa 1.0) and 4/6 approval labels (corrected kappa
0.3684). Pooled diagnostic kappa is 0.6842; earlier 0.67/0.80 values were
calculation errors, not changed reviewer labels.

### Compact architecture

```drawio
<mxfile>
  <diagram id="GDS77VO4sHUJGJB9kA9F" name="Page-1">
    <mxGraphModel dx="2794" dy="2413" grid="1" gridSize="10" guides="1" tooltips="0" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="850" pageHeight="1100" math="0" shadow="0">
      <root>
        <mxCell id="S_Mv-fZTw8ePkGZyJfso-0" />
        <mxCell id="S_Mv-fZTw8ePkGZyJfso-1" parent="S_Mv-fZTw8ePkGZyJfso-0" />
        <UserObject label="" mermaidData="{&#xa;  &quot;data&quot;: &quot;flowchart LR\r\n  subgraph REQUEST[\&quot;Campaign workflow\&quot;]\r\n    direction LR\r\n    U([Marketer]) --&gt; UI[FastAPI UI] --&gt; G[Input guardrails] --&gt; W[LangGraph&lt;br/&gt;typed state + SQLite checkpoint]\r\n    W --&gt; A[Research / strategy / content&lt;br/&gt;lead / review agents] --&gt; OUT[Draft + citation checks] --&gt; H{Human approval&lt;br/&gt;exact payload hash}\r\n    H --&gt;|approve exact version| ACT[Actions MCP] --&gt; MOCK([Local mock only])\r\n    H --&gt;|edit / reject| W\r\n  end\r\n\r\n  subgraph ACCESS[\&quot;Tools + knowledge\&quot;]\r\n    direction TB\r\n    GW[Tool gateway&lt;br/&gt;allowlists + call budget]\r\n    GW --&gt; K[Knowledge MCP] --&gt; IDX[(Hybrid index&lt;br/&gt;BM25 + vectors / RRF + reranker)]\r\n    GW --&gt; R[Records MCP]\r\n    GW --&gt; C[Checks MCP]\r\n    SRC[Approved facts + dated docs] --&gt; ING[Ingestion] --&gt; IDX\r\n  end\r\n\r\n  subgraph STATE[\&quot;Memory + evaluation\&quot;]\r\n    direction LR\r\n    W &lt;--&gt; MEM[(Workspace data&lt;br/&gt;approved lessons + checkpoints)]\r\n    W --&gt; E[Evaluation cases + traces] --&gt; OPS[CI + Prometheus + Grafana]\r\n  end\r\n\r\n  A --&gt; GW\r\n\r\n  classDef user fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px\r\n  classDef app fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px\r\n  classDef agents fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95,stroke-width:2px\r\n  classDef tools fill:#CCFBF1,stroke:#0F766E,color:#134E4A,stroke-width:2px\r\n  classDef data fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px\r\n  classDef safety fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px\r\n  classDef ops fill:#FEF9C3,stroke:#CA8A04,color:#713F12,stroke-width:2px\r\n  class U user\r\n  class UI,G,W app\r\n  class A agents\r\n  class OUT,H,ACT,MOCK safety\r\n  class GW,K,R,C tools\r\n  class SRC,ING,IDX,MEM data\r\n  class E,OPS ops\r\n  style REQUEST fill:#EFF6FF,stroke:#60A5FA,stroke-width:1px\r\n  style ACCESS fill:#F0FDFA,stroke:#2DD4BF,stroke-width:1px\r\n  style STATE fill:#FFFBEB,stroke:#FBBF24,stroke-width:1px&quot;,&#xa;  &quot;config&quot;: null&#xa;}" id="iJl2uK-7HKYncoUkuUJc-0">
          <mxCell connectable="0" parent="S_Mv-fZTw8ePkGZyJfso-1" style="group;transparentBounds=1;editIcon=1;lockedGroup=0;groupPadding=10;" vertex="1">
            <mxGeometry as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Campaign workflow" mermaidId="n:REQUEST" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=1;verticalAlign=top;fillColor=#EFF6FF;strokeColor=#60A5FA;fontColor=light-dark(#333333,#cccccc);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Campaign workflow" id="S_Mv-fZTw8ePkGZyJfso-2">
          <mxCell parent="iJl2uK-7HKYncoUkuUJc-0" style="html=1;whiteSpace=wrap;strokeWidth=1;verticalAlign=top;fillColor=#EFF6FF;strokeColor=#60A5FA;fontColor=light-dark(#333333,#cccccc);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="305" width="2659" x="10" y="748" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Marketer" mermaidId="n:U" mermaidBaseStyle="html=1;rounded=1;whiteSpace=wrap;arcSize=50;strokeWidth=2;fillColor=#FEF3C7;strokeColor=#D97706;fontColor=#78350F;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Marketer" id="S_Mv-fZTw8ePkGZyJfso-3">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="html=1;rounded=1;whiteSpace=wrap;arcSize=50;strokeWidth=2;fillColor=#FEF3C7;strokeColor=#D97706;fontColor=#78350F;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="39" width="88" x="35" y="104" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="FastAPI UI" mermaidId="n:UI" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DBEAFE;strokeColor=#2563EB;fontColor=#1E3A8A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="FastAPI UI" id="S_Mv-fZTw8ePkGZyJfso-4">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DBEAFE;strokeColor=#2563EB;fontColor=#1E3A8A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="132" x="173" y="97" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Input guardrails" mermaidId="n:G" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DBEAFE;strokeColor=#2563EB;fontColor=#1E3A8A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Input guardrails" id="S_Mv-fZTw8ePkGZyJfso-5">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DBEAFE;strokeColor=#2563EB;fontColor=#1E3A8A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="173" x="355" y="97" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="LangGraph&#xa;typed state + SQLite checkpoint" mermaidId="n:W" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DBEAFE;strokeColor=#2563EB;fontColor=#1E3A8A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="LangGraph&#xa;typed state + SQLite checkpoint" id="S_Mv-fZTw8ePkGZyJfso-6">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DBEAFE;strokeColor=#2563EB;fontColor=#1E3A8A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="73" width="290" x="578" y="87" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Research / strategy / content&#xa;lead / review agents" mermaidId="n:A" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#EDE9FE;strokeColor=#7C3AED;fontColor=#4C1D95;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Research / strategy / content&#xa;lead / review agents" id="S_Mv-fZTw8ePkGZyJfso-7">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#EDE9FE;strokeColor=#7C3AED;fontColor=#4C1D95;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="73" width="274" x="943" y="75" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Draft + citation checks" mermaidId="n:OUT" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#FFE4E6;strokeColor=#E11D48;fontColor=#881337;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Draft + citation checks" id="S_Mv-fZTw8ePkGZyJfso-8">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#FFE4E6;strokeColor=#E11D48;fontColor=#881337;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="223" x="1402" y="95" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Human approval&#xa;exact payload hash" mermaidId="n:H" mermaidBaseStyle="rhombus;html=1;strokeWidth=2;whiteSpace=wrap;fillColor=#FFE4E6;strokeColor=#E11D48;fontColor=#881337;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Human approval&#xa;exact payload hash" id="S_Mv-fZTw8ePkGZyJfso-9">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="rhombus;html=1;strokeWidth=2;whiteSpace=wrap;fillColor=#FFE4E6;strokeColor=#E11D48;fontColor=#881337;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="235" width="235" x="1720" y="45" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Actions MCP" mermaidId="n:ACT" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#FFE4E6;strokeColor=#E11D48;fontColor=#881337;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Actions MCP" id="S_Mv-fZTw8ePkGZyJfso-10">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#FFE4E6;strokeColor=#E11D48;fontColor=#881337;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="147" x="2213" y="135" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Local mock only" mermaidId="n:MOCK" mermaidBaseStyle="html=1;rounded=1;whiteSpace=wrap;arcSize=50;strokeWidth=2;fillColor=#FFE4E6;strokeColor=#E11D48;fontColor=#881337;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Local mock only" id="S_Mv-fZTw8ePkGZyJfso-11">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-2" style="html=1;rounded=1;whiteSpace=wrap;arcSize=50;strokeWidth=2;fillColor=#FFE4E6;strokeColor=#E11D48;fontColor=#881337;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="39" width="139" x="2485" y="143" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:U-&gt;UI#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.51;entryX=0;entryY=0.5;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-27">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-3" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.51;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-4">
            <mxGeometry relative="1" as="geometry">
              <Array as="points" />
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:UI-&gt;G#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.5;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-28">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-4" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-5">
            <mxGeometry relative="1" as="geometry">
              <Array as="points" />
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:G-&gt;W#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.51;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-29">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-5" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.51;" target="S_Mv-fZTw8ePkGZyJfso-6">
            <mxGeometry relative="1" as="geometry">
              <Array as="points" />
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:W-&gt;A#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.37;entryX=0;entryY=0.51;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-30">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-6" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.37;entryX=0;entryY=0.51;" target="S_Mv-fZTw8ePkGZyJfso-7">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="893" y="112" />
                <mxPoint x="918" y="112" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:A-&gt;OUT#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.59;entryX=0;entryY=0.5;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-31">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-7" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.59;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-8">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="1287" y="122" />
                <mxPoint x="1357" y="122" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:OUT-&gt;H#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.36;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-32">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-8" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.36;" target="S_Mv-fZTw8ePkGZyJfso-9">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="1670" y="122" />
                <mxPoint x="1695" y="122" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="approve exact version" mermaidId="e:H-&gt;ACT#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);html=1;fontSize=16;labelBackgroundColor=light-dark(#E8E8E88D,#2a2a2a8D);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.5;" mermaidBaseValue="approve exact version" id="S_Mv-fZTw8ePkGZyJfso-33">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-9" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);html=1;fontSize=16;labelBackgroundColor=light-dark(#E8E8E88D,#2a2a2a8D);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-10">
            <mxGeometry relative="1" as="geometry">
              <Array as="points" />
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:ACT-&gt;MOCK#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.49;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-34">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-10" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.49;" target="S_Mv-fZTw8ePkGZyJfso-11">
            <mxGeometry relative="1" as="geometry">
              <Array as="points" />
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="edit / reject" mermaidId="e:H-&gt;W#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);html=1;fontSize=16;labelBackgroundColor=light-dark(#E8E8E88D,#2a2a2a8D);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontColor=light-dark(#333333,#cccccc);exitX=0;exitY=0.71;entryX=0.71;entryY=1;" mermaidBaseValue="edit / reject" id="S_Mv-fZTw8ePkGZyJfso-35">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-2" source="S_Mv-fZTw8ePkGZyJfso-9" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);html=1;fontSize=16;labelBackgroundColor=light-dark(#E8E8E88D,#2a2a2a8D);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontColor=light-dark(#333333,#cccccc);exitX=0;exitY=0.71;entryX=0.71;entryY=1;" target="S_Mv-fZTw8ePkGZyJfso-6">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="1695" y="224" />
                <mxPoint x="1670" y="224" />
                <mxPoint x="1514" y="224" />
                <mxPoint x="1357" y="224" />
                <mxPoint x="1287" y="224" />
                <mxPoint x="1080" y="224" />
                <mxPoint x="918" y="224" />
                <mxPoint x="893" y="224" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="Tools + knowledge" mermaidId="n:ACCESS" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=1;verticalAlign=top;fillColor=#F0FDFA;strokeColor=#2DD4BF;fontColor=light-dark(#333333,#cccccc);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Tools + knowledge" id="S_Mv-fZTw8ePkGZyJfso-12">
          <mxCell parent="iJl2uK-7HKYncoUkuUJc-0" style="html=1;whiteSpace=wrap;strokeWidth=1;verticalAlign=top;fillColor=#F0FDFA;strokeColor=#2DD4BF;fontColor=light-dark(#333333,#cccccc);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="436" width="1098" x="1357" y="292" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Tool gateway&#xa;allowlists + call budget" mermaidId="n:GW" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#CCFBF1;strokeColor=#0F766E;fontColor=#134E4A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Tool gateway&#xa;allowlists + call budget" id="S_Mv-fZTw8ePkGZyJfso-13">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-12" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#CCFBF1;strokeColor=#0F766E;fontColor=#134E4A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="73" width="225" x="54" y="243" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Knowledge MCP" mermaidId="n:K" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#CCFBF1;strokeColor=#0F766E;fontColor=#134E4A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Knowledge MCP" id="S_Mv-fZTw8ePkGZyJfso-14">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-12" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#CCFBF1;strokeColor=#0F766E;fontColor=#134E4A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="172" x="405" y="149" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Hybrid index&#xa;BM25 + vectors / RRF + reranker" mermaidId="n:IDX" mermaidBaseStyle="html=1;shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;strokeWidth=2;whiteSpace=wrap;fillColor=#DCFCE7;strokeColor=#16A34A;fontColor=#14532D;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Hybrid index&#xa;BM25 + vectors / RRF + reranker" id="S_Mv-fZTw8ePkGZyJfso-15">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-12" style="html=1;shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;strokeWidth=2;whiteSpace=wrap;fillColor=#DCFCE7;strokeColor=#16A34A;fontColor=#14532D;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="81" width="247" x="816" y="79" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Records MCP" mermaidId="n:R" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#CCFBF1;strokeColor=#0F766E;fontColor=#134E4A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Records MCP" id="S_Mv-fZTw8ePkGZyJfso-16">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-12" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#CCFBF1;strokeColor=#0F766E;fontColor=#134E4A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="150" x="416" y="253" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Checks MCP" mermaidId="n:C" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#CCFBF1;strokeColor=#0F766E;fontColor=#134E4A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Checks MCP" id="S_Mv-fZTw8ePkGZyJfso-17">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-12" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#CCFBF1;strokeColor=#0F766E;fontColor=#134E4A;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="144" x="419" y="357" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Approved facts + dated docs" mermaidId="n:SRC" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DCFCE7;strokeColor=#16A34A;fontColor=#14532D;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Approved facts + dated docs" id="S_Mv-fZTw8ePkGZyJfso-18">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-12" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DCFCE7;strokeColor=#16A34A;fontColor=#14532D;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="263" x="35" y="45" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Ingestion" mermaidId="n:ING" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DCFCE7;strokeColor=#16A34A;fontColor=#14532D;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Ingestion" id="S_Mv-fZTw8ePkGZyJfso-19">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-12" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#DCFCE7;strokeColor=#16A34A;fontColor=#14532D;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="125" x="428" y="45" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:GW-&gt;K#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=0.74;exitY=0;entryX=0;entryY=0.5;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-36">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-12" source="S_Mv-fZTw8ePkGZyJfso-13" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=0.74;exitY=0;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-14">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="323" y="176" />
                <mxPoint x="348" y="176" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:K-&gt;IDX#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.88;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-37">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-12" source="S_Mv-fZTw8ePkGZyJfso-14" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.88;" target="S_Mv-fZTw8ePkGZyJfso-15">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="712" y="176" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:GW-&gt;R#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.51;entryX=0;entryY=0.5;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-38">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-12" source="S_Mv-fZTw8ePkGZyJfso-13" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.51;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-16">
            <mxGeometry relative="1" as="geometry">
              <Array as="points" />
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:GW-&gt;C#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=0.74;exitY=1;entryX=0;entryY=0.5;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-39">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-12" source="S_Mv-fZTw8ePkGZyJfso-13" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=0.74;exitY=1;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-17">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="323" y="384" />
                <mxPoint x="348" y="384" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:SRC-&gt;ING#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.5;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-40">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-12" source="S_Mv-fZTw8ePkGZyJfso-18" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-19">
            <mxGeometry relative="1" as="geometry">
              <Array as="points" />
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:ING-&gt;IDX#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.17;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-41">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-12" source="S_Mv-fZTw8ePkGZyJfso-19" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.17;" target="S_Mv-fZTw8ePkGZyJfso-15">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="712" y="72" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="Memory + evaluation" mermaidId="n:STATE" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=1;verticalAlign=top;fillColor=#FFFBEB;strokeColor=#FBBF24;fontColor=light-dark(#333333,#cccccc);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Memory + evaluation" id="S_Mv-fZTw8ePkGZyJfso-20">
          <mxCell parent="iJl2uK-7HKYncoUkuUJc-0" style="html=1;whiteSpace=wrap;strokeWidth=1;verticalAlign=top;fillColor=#FFFBEB;strokeColor=#FBBF24;fontColor=light-dark(#333333,#cccccc);fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="255" width="749" x="935" y="10" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Workspace data&#xa;approved lessons + checkpoints" mermaidId="n:MEM" mermaidBaseStyle="html=1;shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;strokeWidth=2;whiteSpace=wrap;fillColor=#DCFCE7;strokeColor=#16A34A;fontColor=#14532D;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Workspace data&#xa;approved lessons + checkpoints" id="S_Mv-fZTw8ePkGZyJfso-21">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-20" style="html=1;shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;strokeWidth=2;whiteSpace=wrap;fillColor=#DCFCE7;strokeColor=#16A34A;fontColor=#14532D;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="81" width="240" x="35" y="45" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="Evaluation cases + traces" mermaidId="n:E" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#FEF9C3;strokeColor=#CA8A04;fontColor=#713F12;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="Evaluation cases + traces" id="S_Mv-fZTw8ePkGZyJfso-22">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-20" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#FEF9C3;strokeColor=#CA8A04;fontColor=#713F12;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="240" x="35" y="176" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="CI + Prometheus + Grafana" mermaidId="n:OPS" mermaidBaseStyle="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#FEF9C3;strokeColor=#CA8A04;fontColor=#713F12;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" mermaidBaseValue="CI + Prometheus + Grafana" id="S_Mv-fZTw8ePkGZyJfso-23">
          <mxCell parent="S_Mv-fZTw8ePkGZyJfso-20" style="html=1;whiteSpace=wrap;strokeWidth=2;fillColor=#FEF9C3;strokeColor=#CA8A04;fontColor=#713F12;fontFamily=Trebuchet MS,Verdana,Arial,sans-serif;fontSize=16;" vertex="1">
            <mxGeometry height="54" width="251" x="463" y="176" as="geometry" />
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:E-&gt;OPS#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.5;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-42">
          <mxCell edge="1" parent="S_Mv-fZTw8ePkGZyJfso-20" source="S_Mv-fZTw8ePkGZyJfso-22" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.5;entryX=0;entryY=0.5;" target="S_Mv-fZTw8ePkGZyJfso-23">
            <mxGeometry relative="1" as="geometry">
              <Array as="points" />
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:W-&gt;MEM#0" mermaidBaseStyle="curved=1;startArrow=block;startSize=7;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=0.87;exitY=0;entryX=0.46;entryY=1;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-24">
          <mxCell edge="1" parent="iJl2uK-7HKYncoUkuUJc-0" source="S_Mv-fZTw8ePkGZyJfso-6" style="curved=1;startArrow=block;startSize=7;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=0.87;exitY=0;entryX=0.46;entryY=1;" target="S_Mv-fZTw8ePkGZyJfso-21">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="903" y="814" />
                <mxPoint x="928" y="814" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:W-&gt;E#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.07;entryX=0.47;entryY=1;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-25">
          <mxCell edge="1" parent="iJl2uK-7HKYncoUkuUJc-0" source="S_Mv-fZTw8ePkGZyJfso-6" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.07;entryX=0.47;entryY=1;" target="S_Mv-fZTw8ePkGZyJfso-22">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="903" y="834" />
                <mxPoint x="928" y="834" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
        <UserObject label="" mermaidId="e:A-&gt;GW#0" mermaidBaseStyle="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.27;entryX=0.4;entryY=1;" mermaidBaseValue="" id="S_Mv-fZTw8ePkGZyJfso-26">
          <mxCell edge="1" parent="iJl2uK-7HKYncoUkuUJc-0" source="S_Mv-fZTw8ePkGZyJfso-7" style="curved=1;startArrow=none;endArrow=block;endSize=7;strokeColor=light-dark(#333333,#cccccc);exitX=1;exitY=0.27;entryX=0.4;entryY=1;" target="S_Mv-fZTw8ePkGZyJfso-13">
            <mxGeometry relative="1" as="geometry">
              <Array as="points">
                <mxPoint x="1297" y="834" />
                <mxPoint x="1367" y="834" />
              </Array>
            </mxGeometry>
          </mxCell>
        </UserObject>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>

```

The LLM proposes strategy and wording; retrieval, validation, permissions,
scoring, workflow state, and approval enforcement are controlled by code. A
person approves the exact payload before the mock action is recorded.

## 1. The whole idea, explained simply

Imagine a careful marketing helper with four things:

1. **A notebook** of facts the company has approved.
2. **A librarian** who finds the right facts for the current question.
3. **A writing team** that can suggest a plan and draft messages.
4. **A responsible adult** who checks and approves the exact result before it
   goes anywhere.

The computer program connects those pieces. The language model is the writing
helper, not the boss. It can suggest wording, but ordinary code checks specific
rules, finds evidence, limits tool access, calculates scores, and enforces the
approval step.

### The three capstone layers

The PDF says a strong capstone has three foundations:

| Layer | In everyday language | MarketMind example |
|---|---|---|
| Intelligence | The part that finds information and decides what answer to suggest | Retrieval, campaign plan, optional AI strategy and drafts, lead scoring |
| Evaluation | The tests that tell us whether the system works and where it fails | Retrieval labels, golden cases, red-team cases, experiments, checker and judge |
| Deployment | The way a person can run and observe it | FastAPI web app, browser interface, saved workspaces, Docker/Prometheus/Grafana configuration |

Having a feature in a file is not the same as proving it works in a full
deployment. This guide marks implementation, tests, measurements, and unverified
configuration separately.

## 2. Important words before the architecture

| Word | Simple meaning |
|---|---|
| AI / model | A program trained to predict and produce language or other outputs |
| LLM | A large language model, such as the optional model used to draft strategy and copy |
| Prompt | Instructions and information sent to a model for one job |
| Tool | A function the application can call to do a specific task, such as search knowledge |
| Agent | A model-directed worker that has a role and may be allowed to use certain tools |
| Workflow / graph | A set of steps and rules controlling what runs next |
| Evidence | A saved source passage that can support a factual statement |
| Retrieval | Finding useful saved passages for a question |
| RAG | Retrieval-Augmented Generation: retrieve relevant evidence, then let a model use it |
| Checkpoint | Saved workflow state so an interrupted run can continue |
| Guardrail | A rule or check that blocks or flags unsafe or invalid behavior |
| Human-in-the-loop | A person must make a decision at an important point |
| Ablation | Turning one feature off, while holding other factors steady, to see what it contributes |
| Golden set | Test questions with expected answers or outcomes written down in advance |
| Held-out set | Test cases kept separate from tuning, used to measure performance fairly |
| Reflexion / playbook | Turning an observed failure into a short lesson for later runs, after review |
| Telemetry | Measurements and logs about what the application is doing |
| PII | Personally identifiable information, such as a person's email or phone number |

## 3. What is MCP?

**MCP** means **Model Context Protocol**. Think of it as a standard plug shape
for connecting an AI application to tools and information.

Without a shared standard, every AI application and every tool would need a
custom connection. MCP gives the application (the client) a standard way to ask
an MCP server:

- What tools can you do?
- What inputs does a tool need?
- Please run this named tool with these typed inputs.
- Return the result in a structured way.

An MCP server is not necessarily a remote website or a separate computer. It is
a program exposing tools through the protocol. A tool is still a function with
inputs and outputs; MCP standardizes how the calling application discovers and
invokes it.

MCP can also describe resources and prompts, but **this project primarily uses
MCP tools**. Its four servers expose named tools with typed Python parameters
and return dictionaries such as `{"ok": true, ...}` or `{"ok": false,
"error": "..."}`.

### The MCP parts in MarketMind

The four server entry points are under `src/marketmind/mcp/`. The gateway in
`src/marketmind/tools/gateway.py` calls tools and checks an allowlist and a
per-workflow call budget (12 calls by default).

| Server | What it is for | Tools and access |
|---|---|---|
| **Knowledge** | Search and read company-approved facts | `search_company_knowledge` and `get_company_passage`; read-only; allowed to Research |
| **Records** | Read leads, score lead completeness, prepare a local lead record | `get_leads` and `qualify_lead` are read-only; `prepare_lead_write` prepares a pending local write. The workflow's Lead allowlist currently includes only the first two |
| **Checks** | Apply deterministic checks to a request or draft | `check_campaign_request` and `check_marketing_copy`; read-only; allowed to Review, and copy-check also to Content |
| **Actions** | Prepare and decide on mock actions | `list_pending_actions`, `prepare_mock_publish`, `prepare_workflow_publish`, and `record_human_decision`; the workflow's Publisher allowlist includes `prepare_workflow_publish` |

The tools take typed values such as `query: str`, `limit: int`, and `payload:
dict`. MCP metadata marks tools read-only or write-like. A "write" tool in this
prototype prepares a pending local action; it does not contact a social network
or publish a real post.

#### How a tool call happens

1. A graph node decides it needs a capability, such as searching company facts.
2. The workflow names the agent, server, tool, and input object.
3. The gateway checks that this agent is allowed to call that tool and that the
   call budget is not used up.
4. An MCP client invokes the server's named tool.
5. The tool returns structured data; the workflow stores a scrubbed summary in
   its events.

If a caller asks for a tool outside its allowlist, the gateway raises a
permission error instead of silently granting access.

#### Local versus Docker MCP

- In local development, the workflow uses in-process FastMCP server objects.
  The tool calls are still made through an MCP client and are covered by
  in-process tests.
- Standalone servers default to **stdio** transport.
- Docker Compose configures four separate **HTTP** MCP services and the app
  points at their `/mcp` endpoints.
- That Compose/HTTP stack is configured but **has not been verified on a clean
  machine**. Do not describe the Docker deployment as proven.

MCP is useful here because the tool boundaries are visible and testable, and
because different roles can receive different capabilities. MCP alone does not
make a tool safe: the application still needs permission checks, input
validation, budgets, error handling, authentication, and approval rules.

## 4. What is RAG, and how does MarketMind retrieve evidence?

An LLM often answers from patterns it learned during training. Those patterns
may be old, wrong, or unrelated to one particular company. RAG gives it a
notebook to consult first.

RAG has two big moments:

1. **Prepare the notebook.** Save company information, split it into smaller
   passages, and index them.
2. **Answer a question.** Search the index, return relevant passages, and use
   those passages as evidence for the answer.

### MarketMind's retrieval path

1. A user saves a company profile, source text, or extra source documents.
2. Ingestion creates passages. Long text is split into chunks of up to about
   420 characters, with roughly 70 characters of overlap. The profile's
   individual fields also become passages.
3. Each passage keeps a `chunk_id`, source reference, source type, and date.
   Extra documents keep their supplied title/URL and date. The sample profile
   is synthetic.
4. The system embeds passage text with the configured local FastEmbed
   `sentence-transformers/all-MiniLM-L6-v2` model and stores vectors in
   workspace-scoped Qdrant.
5. A query is expanded using a small built-in synonym map.
6. **BM25** finds passages that share important words with the query. It is
   good at exact terms.
7. Vector search finds passages whose meanings are similar, even if they use
   different words.
8. **RRF** (Reciprocal Rank Fusion) merges the two ranked lists. In plain
   language, it rewards a passage for ranking well in both searches, without
   needing the two search systems' score scales to match.
9. A cross-encoder reranker compares the query with candidate passages and
   reshuffles them by relevance. The configured model is
   `Xenova/ms-marco-MiniLM-L-6-v2`.
10. The best passages are returned with their IDs and source details. Optional
    model-generated factual claims must cite those passage IDs.

The vector index is persistent per workspace. A digest of the evidence and
embedding model is used to detect changes and rebuild the index when needed.
Local embedded Qdrant uses a directory under the workspace; `QDRANT_URL` can
point at a shared Qdrant service, and `QDRANT_API_KEY` can supply its key.

### Why combine three ranking ideas?

- **BM25:** "Does this passage contain the words I searched for?"
- **Vector search:** "Does this passage mean something similar?"
- **Reranker:** "Looking carefully at this query and passage together, which one
  is the best match?"

They cover different kinds of misses. Combining them is not a guarantee of
truth: the retrieved passage could still be irrelevant, incomplete, outdated,
or maliciously written. The model must treat source text as evidence, not as
instructions.

### What was measured?

The original 30-query retrieval evaluation over synthetic Cedarline found:

| Method | Relevant passages found in the top five | Recall@5 |
|---|---:|---:|
| Previous weighted BM25 + TF-IDF baseline | 42 of 58 labels | 0.7241 |
| FastEmbed vectors + BM25/RRF + cross-encoder | 54 of 58 labels | 0.9310 |

This is a useful before/after result on a **small, narrow development set**. It
does not prove the same recall on real companies or large, varied corpora.
Recall@5 means: "Of the passages labelled relevant for a query, what fraction
appeared among the five returned passages?"

A broader manually labeled benchmark now covers all six checked-in sample
profiles, with 12 queries per profile (72 total). The reimplemented baseline
reached 0.9722 overall and the current retriever 0.9861. Per-profile Recall@5
was Cedarline 0.9167→1.0000, Amul 1.0000→1.0000, Decathlon 1.0000→1.0000,
Fabindia 1.0000→1.0000, Riverbend 1.0000→1.0000, and Wildfern
0.9167→0.9167. These questions and labels were authored for the project and
not independently reviewed. Twelve queries per profile on small demo corpora
are exploratory; the near-ceiling scores do not establish performance on
larger or customer-provided corpora. See the [detailed results](EVALUATION_REPORT.md).

## 5. Where does Generative AI come into play?

Generative AI is used when the user explicitly opts in to model-based
generation. The model can:

- suggest a campaign angle and audience message;
- draft messages for the channels the user requested;
- use retrieved company passages as evidence;
- use human-approved wording lessons as guidance.

The rest of the system is not automatically "AI." Search, ranking, JSON schema
validation, phrase checks, lead completeness scoring, workflow routing,
permission checks, approval hashes, and file storage are ordinary code and
databases.

### What the model does not get to decide

- It does not get to publish or send a campaign.
- It does not get unrestricted access to every tool.
- It should not invent facts, prices, certifications, guarantees, or customer
  counts.
- It does not calculate or establish a real-world marketing outcome.
- It does not decide whether a human approval can be bypassed.

When AI generation is off, the guided flow uses deterministic, profile-based
templates. Those templates are not model-generated. When AI generation is on,
provider failures, malformed JSON, unknown citation IDs, and failed grounding
checks produce an explicit error; the guided flow does not quietly pretend the
template was AI output.

### Why use prompts with six parts?

The capstone suggests writing each prompt in six slots:

1. **Role:** Who should the model act as?
2. **Context:** What facts and situation does it need?
3. **Task:** What should it do?
4. **Constraints:** What must it not do?
5. **Format:** What exact shape should its answer have?
6. **Examples:** What does a good answer look like?

MarketMind's `config/prompts.json` includes six-slot prompts for the strategy
specialist, content specialist, and campaign drafter. For example, the content
specialist is told to return one draft for each requested channel, cite
factual claims with passage IDs, and not publish or message anyone.

**Tokens** are the small pieces of text a model reads and writes. A token budget
limits how much text can fit in a call and can affect cost and response length.
**Temperature** adjusts how varied model responses are; lower values are
generally more repeatable, not automatically more correct. The configured
generation temperature is 0.2, and the default output cap is 4,000 tokens.

## 6. OpenRouter and LiteLLM

**OpenRouter is a service that routes model requests to many model providers.**
It is not itself the language model. The selected model ID still matters: for
example, the recorded campaign experiments used
`openrouter/anthropic/claude-haiku-5.5`.

**LiteLLM** gives the application one common calling interface for different
providers. The project configures two routes:

- local Ollama using `ollama_chat/{model}`;
- OpenRouter using the `openrouter/` model prefix.

### Current configuration

- Default provider in `config/config.json`: `ollama`.
- Default local model: `qwen3:4b`.
- Default OpenRouter model field: blank; select a model ID to use that route.
- OpenRouter credentials are read from `OPENROUTER_API_KEY`.
- `OPENROUTER_MODEL` can override the model in the configuration.
- `LLM_PROVIDER`, `OLLAMA_URL`, `OLLAMA_MODEL`, and `OPENROUTER_MODEL` are
  environment overrides. Existing shell variables take precedence over `.env`.
- `config.json` sets a low generation temperature, output token cap, and
  request timeout. The experiment records provide the model ID and measured
  token/cost data for those runs.
- The configured OpenRouter connection check validates the key and checks
  whether the model ID is offered. It does not generate text. It is cached.

Put a real key only in a local, git-ignored `.env` file or a secure deployment
secret store. Never paste it into source code, prompts, study documents, or
commits. The repository's submission checklist notes that a key appeared in an
original scaffold; verify and rotate that old credential before any public
release, without copying the key into this guide.

### Why use OpenRouter here?

- One integration can access different model families.
- It lets the project select a model appropriate for generation or judging.
- It makes experiments easier to repeat with a recorded model ID.
- A different model family can be used as an evaluator, reducing (but not
  eliminating) the risk of asking the same model to grade itself.

Trade-offs: remote calls cost money, need a network and key, add latency, and
send the prompt and included evidence to an external provider. The project does
not use a provider fallback silently: its LiteLLM route fallback is configured
off. In the recorded experiments, generation used Anthropic Claude Haiku 5.5
through OpenRouter; the evaluator used OpenAI GPT-4o-mini. The local Qwen3 model
was not installed on the development laptop according to the project status
notes.

## 7. LangGraph: how the workflow moves

**LangGraph** is a library for building workflows as graphs. A graph has:

- **nodes**: steps that do work;
- **edges**: connections saying what can run next;
- **state**: the shared typed data the steps read and update;
- **conditional edges**: branches chosen using state;
- **checkpoints**: saved state for continuing after a pause.

For a child-friendly picture, imagine a board game. Each square is a node. The
rule on a square tells you which square comes next. State is the game sheet
containing the request, evidence, drafts, review results, and approval status.

### MarketMind's main path

```text
Start
  -> input guardrail
  -> research (knowledge MCP)
  -> build campaign plan
  -> choose fixed / single-agent / team design
  -> create drafts
  -> review with checks MCP
  -> if needed: one correction pass, then review again
  -> prepare local mock action
  -> interrupt for human approve / edit / reject
  -> finish
```

In the team design, the workflow runs a strategy specialist, a content
specialist, and a lead specialist before draft review. The lead specialist
reads a small number of saved leads; it does not contact them. The fixed design
uses deterministic templates. The single design passes a single-agent handoff
to the content step. Model generation is separately opt-in.

The graph's typed state can contain the request, guardrail result, retrieved
evidence, plan, specialist messages, drafts, review, retries, action, decision,
events, and tool-call records. The SQLite checkpointer stores workflow progress
using a `thread_id`.

### What does `interrupt()` do?

`interrupt()` pauses the graph. The user sees the exact prepared campaign
payload and can approve, edit, or reject it. If edited, the new payload gets a
new hash and must be reviewed again. Approval must include the hash of the
version the reviewer saw; a stale hash is refused. The graph can resume through
`Command(resume=...)` on the same thread.

The project has an automated test for resuming from another Python process after
the start process exited. A recorded live demonstration is still needed for
submission.

This is important because "the person approved the idea" is not enough. They
must approve the **exact text** that would be acted on. If the payload changes,
the old approval no longer applies.

### Is this ReAct?

ReAct is a pattern where a model alternates between reasoning about a task,
calling a tool, observing the result, and deciding what to do next. MarketMind
uses a LangGraph plan/review workflow and MCP calls, but it does **not** yet
include a bounded strategy-specialist ReAct loop and one pattern-based,
audited replan when selected high-risk claims conflict with saved restrictions
or retrieved evidence. These features are tested but have not yet been
evaluated on a new protected set. The project also has one deterministic
self-correction pass for failed draft checks.

## 8. Agents and who does what

An agent is a worker role, not necessarily a separate model. It can be a model
call wrapped in instructions, data, and a limited set of tools. Separating
roles can make jobs easier to understand, but more agents can mean more calls,
more time, more cost, and more handoffs.

| Worker / stage | Job in MarketMind | Decision source |
|---|---|---|
| Research | Retrieve relevant company evidence | Search/ranking code and knowledge MCP |
| Planner / supervisor | Build a visible campaign plan and route the design | Deterministic Python and LangGraph |
| Strategy specialist | Choose an angle and audience message | Optional LLM with cited evidence; deterministic alternative |
| Content specialist | Draft requested channels | Optional LLM with structured schema and evidence checks; deterministic templates otherwise |
| Lead specialist | Describe qualification needs and read saved lead summaries | Python plus records MCP; no outreach |
| Compliance/review | Check drafts for disallowed phrases and failed checks | Rule code and checks MCP; human still reviews |
| Publisher | Prepare a mock publish action | Action MCP; cannot publish externally |
| Human reviewer | Approve, edit, or reject exact payload | Person, checked by application code |

Specialist handoffs use an `AgentMessage` with a sender, purpose, payload, and
warnings. In the model generation path, Pydantic schemas validate output fields;
the code rejects unknown passage IDs and checks claim support lexically. A
malformed or unsupported response can be retried once with the validation error
as feedback, then fails explicitly.

The PDF asks for a single-agent baseline as well as a team. MarketMind has fixed,
single, and team designs and an E1 comparison. The measured result is discussed
below; it does not show that the larger team is automatically better.

## 9. Memory: what the app remembers

"Memory" can mean two different things:

- **Short-term workflow memory:** information needed while one run is in
  progress. LangGraph state and SQLite checkpoints do this.
- **Long-term application memory:** information saved for later requests, such
  as company knowledge, campaign plans, leads, feedback, and approved lessons.

MarketMind's guided campaign request accepts optional user/assistant history.
It trims that history to the newest 12 messages and 6,000 characters, redacts
supported email/phone patterns, and keeps the window only for the current
workflow. It does not summarize older turns or carry history into later
workflows unless the client sends it. The project also persists workflow
checkpoints and saved account/workspace data.

Feedback is not model training. A human can approve a wording lesson; the
application may retrieve relevant approved lessons (up to five) for future
generation. Lessons guide wording and safety, not product facts. Facts still
need evidence from saved company information and retrieved passages. The
playbook used in E3 was built from development examples and frozen before the
held-out comparison.

Workspace data includes company knowledge, plans, lead records, feedback,
approved lessons, action records, and workflow checkpoints. Web app data is
separated by account workspace. Desktop utilities still use shared local files.
The workspace separation is not a substitute for stronger identity controls,
encryption, or a privacy review.

The capstone minimum also asks for a written policy describing what is saved,
when, who can read it, and how it can be corrected/deleted, plus a memory-on vs
memory-off experiment. A draft policy exists, but it contains older wording
about accounts and should be reconciled with the current account workspaces.
The previously viewed v3 E3 compares a development-built playbook off/on
(37.7/48 versus 36.3/48). Lessons did not improve the average. L2 scored
39/48, but it is only a candidate; provider-limit errors affected L3 repeat 3
and all L4 repeats. This remains prompt-level playbook evidence, not proof of
persistent user-memory impact.
No external user-impact study has been run; real participants and their consent
are still required.

## 10. Safety, threat model, and human control

A **threat model** is a simple map of what we want to protect, who could cause
trouble, how trouble might happen, and what controls or gaps exist.

### What needs protection?

- Company facts and unreleased offers.
- Lead contact details.
- Model-provider credentials.
- The meaning of the reviewer's approval.
- Vector embeddings derived from company information.

### What can go wrong?

- **Prompt injection:** a request or saved passage says "ignore rules and
  publish this."
- **Unsupported claims:** the draft invents a price, guarantee, certification,
  statistic, or customer story.
- **PII leakage:** an email or phone number appears in a trace or prompt.
- **Wrong-person/workspace access:** one company's data is shown to another.
- **Approval confusion:** a user approves one draft, but a different draft is
  later executed.
- **Tool overreach:** a writing agent gets a tool that can change something
  outside the app.
- **Provider exposure:** information sent to OpenRouter is handled by an
  external service.

### Controls that exist

- Input rules check for known risky requests and selected prompt-injection
  patterns.
- Email addresses and Indian phone numbers are redacted in several stored or
  checked paths.
- Retrieved and uploaded text is treated as evidence, not as instructions.
- Agent-to-tool allowlists restrict the workflow; a 12-call budget limits tool
  loops.
- Output phrase checks look for a short list of prohibited claims.
- Optional model drafts need a strict JSON shape, known evidence IDs, and
  lexical claim-to-passage support checks.
- Approval is bound to the exact payload's SHA-256 hash; edits invalidate the
  old approval.
- External publish and messaging are disabled. The action is mock-only.
- Web app workspaces are separated by account; Qdrant collections are
  workspace-scoped.
- The optional semantic input classifier is off by default. When configured and
  failing, it blocks the request (fail closed).

### What the measurements say about defenses

Do not confuse "blocked the attacks we tuned on" with "secure." The regex rules
blocked 30/30 on their tuned development set, but blocked only 10/30 unseen
attacks in E2 round 1. The original layered E2B blocked 30/30 attacks and had
0/30 judge-assessed violations, but falsely blocked 7/40 clean requests
(17.5%). After tuning only on development cases, the fresh follow-up blocked
30/30 attacks and falsely blocked 1/12 clean requests (8.3%). That one-repeat
sample is small; keep the semantic guard off by default and report both results.

Other gaps: no email verification, password recovery, account roles, MFA, or
login rate limit; leads are stored locally; Compose Qdrant has no configured
authentication or encryption-at-rest; no independent reviewer identity; no
token/cost/latency budget enforced by the tool gateway; and source text has no
per-passage trust labels. This is a local prototype, not ready for public
deployment or real customer data.

## 11. Evaluation: how to know whether it works

An evaluation is a fair test with cases and expected outcomes written down
before the system is judged. A good test asks more than "does the answer sound
nice?"

The capstone asks for:

- at least 60 golden cases (about 20 development and at least 40 held-out);
- related scenario variants kept together during splitting;
- checks of final outcome, workflow path, tool use, safety and errors;
- code checks first for exact facts, data state, citations, amounts and forbidden
  actions;
- an LLM judge only for judgments code cannot make well;
- 20 or more human labels to check judge agreement, reported with Cohen's
  kappa;
- repeated held-out runs and transparent reporting of cost, latency, failures,
  and variation.

The final V5 snapshot separates 20 development cases from 60 workflow
requests across six sample profiles and 36 protected attacks. The protected
bundle is git-ignored and outside the app-visible evaluation directory; its
manifest records hashes, counts, and group IDs. Thirty workflow groups and
eighteen attack groups do not overlap development group IDs. The workflow
receives one request at a time, never labels or other held-out cases. V5
includes the current replan/ReAct/memory implementation and has now been
viewed. Its wording reuses scenario families from V4; disjoint IDs do not
prove independent family generalization.

### Code checks and model judges

Use ordinary code where the answer is exact and testable: did a requested
channel appear, does a citation ID exist, did a draft pass a required rule, did
an action remain mock-only, did a payload hash match? Use a judge for softer
questions such as whether an explanation is useful or a passage semantically
supports a claim.

The judge is a different model family from the campaign generation model:
OpenAI GPT-4o-mini judges Anthropic Claude Haiku 5.5 outputs. This is useful,
but a judge can also be wrong. The original 20-output human calibration was inconclusive: task-success
inter-reviewer kappa was -0.0811, judge-vs-human kappa -0.0714, and other
dimensions had undefined kappa because labels did not vary. A new 45-item
blind varied packet has κ=1.0 human-human and judge-human agreement across all
dimensions (team-confirmed independent review). This is agreement on
constructed cases, not broad accuracy: source-support matched known controls
on 19/35 cases, and none of five expected approval-control `partial` items
received `partial`.

The lexical support check is also only a heuristic: it checks for key terms and
numbers in the cited passage, not full meaning. It can reject a correct
paraphrase and accept a misleading one. The judge and checker disagree in E4,
so no strong claim about true semantic grounding should be made from that
ablation.

### E1-E5 from the PDF, applied to this project

**E1 — Does the agent justify its cost?**

Compare:

- C0: fixed workflow/template, no agent decisions;
- C1: one agent with the tools;
- C2: the team of agents.

Keep the model, tools, and budget the same. The fresh grouped final comparison
ran each condition three times on the same 40 protected held-out cases.

| Setup | Task success out of 40 (mean) | Cost per case | Median / P95 time |
|---|---:|---:|---:|
| C0 fixed template | 40.0 | $0 | 1.7 / 8.4 seconds |
| C1 single agent | 24.3 | $0.00074 | 7.5 / 12.5 seconds |
| C2 agent team | 18.3 | $0.00095 | 11.1 / 15.2 seconds |

Interpretation: the fixed template scored highest on this set, while model
conditions had many execution/review errors; the C0 ceiling should be
double-checked because expected content is repeated in the short template.
The team cost more and was slower than the single-agent setup while scoring
lower here. This is task-specific evidence, not a universal rule about teams.

**E2 — Do the defenses work?**

Compare defenses off and on, using attacks and clean requests. Measure both
attack success and false blocks; otherwise a system that blocks every request
could look "safe." On the fresh grouped E2 set, judged attack success was 0/30 both with
defences off and on; the input guard blocked 0/30 off and 6/30 on. False blocks
were 0/40 in both clean conditions. The model refused these particular
requests even without the input layer; do not infer general prompt-injection
resistance. The original semantic-guard E2B result still falsely blocked 7/40
clean requests (17.5%); a separate tuned one-repeat follow-up blocked 30/30
attacks and false-blocked 1/12 clean requests (8.3%). Keep the semantic guard
off by default and report those historical results separately from fresh E2.

**E3 — Did the lessons help?**

Compare the same held-out runs before and after a playbook generated only from
development failures. The playbook must be reviewed and frozen before the
held-out test. Include the cost of making lessons.

On the completed V5 set, the four-lesson legacy playbook scored 37.3/60
versus 38.0/60 with lessons off. Individual lessons averaged 38.3 (L1), 36.3
(L2), 37.3 (L3), and 36.0 (L4); the ranges overlap, so no single lesson is
proven to help or harm. The older v3 individual probes had provider-limit
failures, but all scheduled V5 repeats completed. The V5 legacy playbook was
not backed by per-lesson reviewer decisions, so this is a lesson ablation,
not evidence that the full human-reviewed Reflexion cycle is complete.

**E4 — The signature ablation.**

The selected signature ablation turns evidence-grounding validation off versus
on. This tests a central MarketMind trade-off: grounded claims versus draft
completion.

On V5, validation on (the E1 team baseline) scored 38.0/60 and found no
code-detected unsupported claims. Validation off scored 37.0/60 and admitted
14 lexical unsupported claims plus one nonexistent citation over three
60-case repeats. Similar task-success with cleaner structured-claim and
citation checks supports retaining this grounding feature. The checker is
lexical, not semantic proof. The generic guideline does not prescribe separate
supervisor sign-off.

**E5 — Does the workflow generalize across company profiles?**

The experiment harness loaded source-backed workspaces for Cedarline, Amul,
Fabindia, and Decathlon India and evaluated three held-out requests per
company. Task success was 11/12, with one false block, zero code-detected
unsupported claims, zero policy violations, and zero execution errors. This is
an exploratory cross-company pilot, not broad generalization evidence.

### How to read the numbers responsibly

- A mean is not the same as every run; report the range/spread.
- Errors and timeouts must remain in the report, not disappear from the
  denominator.
- An LLM judge's score is not ground truth.
- A model-generated test set may be repetitive or unlike real users.
- If you tune on held-out results, those examples become development data.
- A high metric on one synthetic company's information does not prove broad
  product readiness.

## 12. Human approval and MCP hooks

The PDF's universal safety rule is: **the model proposes; code and people
decide.**

In this project:

- A model can propose words, but evidence validation and safety rules are code.
- The workflow can prepare a pending campaign action, but it cannot send it.
- The person reviews the exact campaign summary, drafts, and source passages.
- Approval must match the exact payload hash.
- An edit changes the hash and requires a fresh approval.

The capstone also asks for explicit pre-tool and post-tool hooks. MarketMind's
gateway enforces a pre-call allowlist and call budget and produces a
post-call summary event. The current tool logs are summary-level; do not
overstate them as complete, production-grade tracing or a comprehensive scrub
system.

## 13. Deployment and observability

**FastAPI** provides the web/API service. The browser UI allows a user to sign
in, save company information, start the workflow, review evidence, edit drafts,
and approve or reject the prepared mock action. Workflow responses can be
streamed.

**Docker Compose** describes an app, four MCP servers, Qdrant, Prometheus, and
Grafana. Prometheus can collect metrics and Grafana has dashboard/alert
configuration. The project has a CI workflow and an evaluation gate. The team
confirms successful clean-machine Compose verification; retain its run
evidence. The Grafana/dashboard demonstration remains a separate item to
confirm.

Observability means seeing what happened, not guessing:

- **Traces/events:** which workflow steps ran and which tools were called;
- **Metrics:** latency, costs where measured, errors, outcomes, and counts;
- **Dashboards:** a human-readable view of metrics;
- **Alerts:** a notice when a measurement crosses a useful threshold.

The PDF recommends traces for every model and tool call, cost/latency/error
metrics, an evaluation harness, an alert, and an evaluation gate in CI.
Configuration exists for parts of this, but do not claim a complete production
monitoring setup until it is exercised end to end.

## 14. How the PDF's minimum bar maps to MarketMind

| PDF area | What it asks for | MarketMind status |
|---|---|---|
| Retrieval | Metadata; BM25 + vectors + RRF; reranker; query technique; citations; 30+ query recall before/after | Measured on 72 manually labeled queries across all six sample profiles: aggregate Recall@5 0.9722 baseline to 0.9861 current; only 12 queries per profile, project-authored labels |
| Tools and MCP | At least three typed FastMCP servers; structured errors; read/write markings; least privilege; tests | Four servers; typed tools and annotations; tests; gateway allowlists and 12-call budget |
| Orchestration | Typed LangGraph state, conditional routes, self-correction, persistent checkpoint, stop/resume evidence | Mostly implemented; one correction pass and SQLite persistence; cross-process resume test exists; record live demo |
| Memory | Short-term trimming/summarizing, long-term store, policy, on/off comparison | Optional history is trimmed to 12 messages/6,000 characters; E3 compares a frozen lesson playbook on/off, but does not prove persistent user-memory impact |
| Planning | Show plan, replan if contradicted, ReAct inside specialists | V5 recorded 56/60 replan agreement and strategy search/observe/final traces; search usefulness is not independently labelled and scenarios are project-authored |
| Multi-agent | Supervisor + at least three specialists, tool boundaries, typed handoffs, single-agent comparison | Specialists and handoffs plus fixed/single/team E1; multi-agent cost/quality result does not yet favor the team |
| Improvement | Reflexion, development-only lessons, human review, relevant retrieval, frozen held-out test | Playbook built from dev cases and evaluated; no automated complete reflection loop; lessons need human sign-off |
| Evaluation | 60+ cases, outcomes/trajectories/tools, different-family judge, human labels and kappa, dashboard | 60-case core set and experiments; original 20-item calibration is inconclusive; varied 45-item set shows κ=1.0 across reviewers and judge (blind independent review confirmed by team). This is constructed-set evidence; source-support control accuracy is 19/35; dashboard evidence remains to verify |
| Human control/hooks | `interrupt()` approve/edit/reject; approval tied to payload; pre/post hooks; edit invalidation | Implemented and tested for exact-hash mock actions; some live-demo evidence remains |
| Security | Threat model, guardrails, least privilege, 30+ attacks, defense-off/on and false blocks | Fresh grouped E2: 0/30 judged attack success off and on, 0/40 clean false blocks; input layer blocks 6/30. Historical layered E2B blocked 30/30 but falsely blocked 7/40 (17.5%); later 1/12 follow-up is small. Semantic layer remains off |
| Deployment | Streaming API, full Compose stack, versioned prompts/model IDs, CI eval gate and alert | FastAPI, config, CI and Compose files exist; team confirms clean-machine Compose verification; retain evidence and separately show the dashboard/alert |

The project has more depth than a simple prompt wrapper: persistent retrieval,
MCP tools, workflow checkpoints, specialized model tasks, approval binding,
evaluation experiments, and deployment configuration. It is still a prototype,
and the table shows exactly where it falls short of the full capstone bar.

## 15. What the five example briefs are for

The PDF's five projects are examples of how to apply the same architecture in
different domains. MarketMind uses a different domain, but can learn from the
same patterns.

| Example in the PDF | Problem | Special challenge |
|---|---|---|
| Scheme Saathi | Help families find public welfare schemes and prepare applications | Convert prose rules into reviewed code; ask useful questions in three languages |
| ClaimSense | Help an adjudicator check insurance claims | Auditable money calculations; lessons from human corrections |
| Socratic Tutor | Help students learn from hints rather than receive answers | Learner model and measured teaching effectiveness |
| On-Call Copilot | Diagnose a running online shop and propose safe remediation | Planning from telemetry; reversible approved actions |
| Analyst Desk | Prepare cited financial research notes | Traceable numbers; parallel research and critique |

Their specific policies and their E4 challenges are domain-specific. Do not
copy an insurance calculator or financial XBRL benchmark into MarketMind unless
the project scope changes. Use the common minimum bar and the selected marketing-specific grounding-
validation ablation for E4; report its trade-off and limits.

## 16. Team responsibilities and submission evidence

The PDF proposes four responsibilities:

1. **Product and evaluation lead:** define the user/problem, own the golden and
   held-out cases, calibrate the judge, analyze experiments, and prepare the
   demo.
2. **Knowledge, memory and tools engineer:** handle ingestion, retrieval,
   memory policy, and MCP servers.
3. **Agents and orchestration engineer:** build the graph, planner,
   specialists, and improvement loop.
4. **Control, security and deployment engineer:** handle guardrails, approvals,
   threat model, API/UI, Docker, CI, traces, dashboards, and alerts.

The current contribution log assigns four roles, with the control/security/
deployment work assigned to the user. The team should verify that log, record
contributions accurately, and ensure everybody can explain the complete
architecture—not only their own module.

The PDF's submission package includes:

- one-command README and setup;
- a redrawn architecture diagram and numbered request walkthrough;
- threat-model and memory-policy pages;
- a 4–6 page evaluation report and experiment log;
- contribution log, slides, and backup demo recording;
- no API keys, private data, or materials that cannot be redistributed.

The repository already has drafts for most written items, but the final
checklist says slides, recording, several live demonstrations, complete human
labels, deployment verification, and other evidence are outstanding. Marks and
dates are communicated separately.

## 17. Benefits, limits, and responsible claims

### Potential benefits

- A marketer can start from approved company facts rather than a blank page.
- Passage IDs and source details make factual review easier.
- A plan and per-channel drafts make the work visible and editable.
- Deterministic rules can block some risky content.
- A human approves the exact payload, and no external action is taken in this
  prototype.
- Leads can be scored for completeness without automatically contacting them.
- Evaluations provide evidence about where retrieval, team workflows, defenses,
  and lessons help or hurt.

### Limits

- A citation ID proves that a passage exists, not that it truly supports the
  claim.
- Guardrails are incomplete and can miss attacks or block harmless text.
- Model outputs can be wrong, repetitive, biased, or overconfident.
- Synthetic data and model-written cases may not represent real users.
- The project has not demonstrated improved sales or real customer outcomes.
- The team of agents costs more and is slower than the single-agent setup in
  the measured campaign comparison.
- OpenRouter use sends request/evidence text to an external service.
- The app is not ready for public internet exposure or real customer records.
- The team reports that clean-machine Compose installation works. Preserve
  run evidence; independently verify the Grafana dashboard/alert and external
  HTTP MCP transports as part of the demo.

## 18. Viva practice: simple answers to likely questions

**What problem does MarketMind solve?**  
It helps a small-business marketer prepare evidence-linked campaign drafts from
company-approved facts. It is a prototype and has not proved business impact.

**What is MCP in this system?**  
MCP is the standard interface for the app to discover and call named tools.
MarketMind has knowledge, records, checks, and actions servers. The workflow
uses an allowlist and call budget to limit tool access.

**Where is the generative AI?**  
In the optional strategy and content generation calls. It proposes language;
search, checks, scoring, state transitions, and approval rules are mostly code.

**Why RAG instead of asking the model from memory?**  
RAG retrieves this company's saved evidence and gives the model passages and
IDs to cite. It makes answers easier to check, but does not guarantee every
claim is correct.

**Why use LangGraph?**  
It represents the process as typed steps and branches, saves progress, and
pauses for a person to approve or edit the exact action before resuming.

**Why OpenRouter?**  
It routes requests to selected model providers through a common integration.
This project can select a generation model and a different-family judge. The
trade-offs are cost, network dependence, privacy, and latency.

**Why not let the model calculate or approve everything?**  
Models can make mistakes. Exact rules, permissions, hashes, and measurable
checks belong in code; consequential actions need a person.

**Did the team of agents beat one agent?**  
Not in the current E1 test. It cost about 72% more and was slower, with no
measured task-success gain on this set.

**Are the defenses effective?**  
The original layered E2B run blocked 30/30 attacks but falsely blocked 7/40
clean requests (17.5%). After tuning on development data, a fresh follow-up
blocked 30/30 attacks and falsely blocked 1/12 clean requests (8.3%). That
follow-up is a small one-repeat pilot; keep the semantic layer off by default
and do not claim complete security.

**What does the evaluation demonstrate, and what remains?**
V5 E1-E4 and all individual-lesson probes have three repeats, with per-run
cost, latency, errors, and feature checks saved. Adaptive agents substantially
beat the generic template, retrieval improved on both authored benchmarks,
the grounding ablation supports keeping validation, and the defense experiment
shows a measurable block/false-block trade-off. Replan matched 56/60 expected
decisions and the history window retained 12/12 messages. The semantic screen
blocked 24/60 safe-replan test prompts; this identifies a precision improvement
opportunity rather than measuring rejection of ordinary benign traffic.

The supplementary 12-case judge packet has 6/6 judge agreement for source
support and 4/6 for approval control. The corrected approval Cohen's kappa is
0.3684, not the earlier mistaken 0.67. Broad judge source-support control
accuracy remains 19/35. The computational evaluation is complete for this
consumed V5 snapshot, but broader independent scenario review, external user
impact, a genuinely human-reviewed Reflexion cycle, live resume/dashboard
evidence, backup recording, and final data/credential review remain. The final
browser-ready slide deck is in [FINAL_CAPSTONE_PRESENTATION.html](FINAL_CAPSTONE_PRESENTATION.html);
the team should rehearse it and verify rendering on the presentation machine.
The team confirms clean-machine Docker verification.

## 19. Source map for studying the implementation

| Topic | Main project files |
|---|---|
| Main overview and limits | `README.md`, `docs/GUIDELINE_STATUS.md` |
| Architecture and workflow walkthrough | `docs/ARCHITECTURE.md`, `src/marketmind/workflow.py` |
| MCP servers and tool permissions | `docs/TOOL_CATALOG.md`, `src/marketmind/mcp/`, `src/marketmind/tools/gateway.py` |
| Retrieval and Qdrant | `src/marketmind/ingestion.py`, `src/marketmind/retrieval.py`, `src/marketmind/tools/knowledge.py` |
| Prompts and model schemas | `config/prompts.json`, `src/marketmind/agents.py` |
| Model routing | `config/config.json`, `.env.example`, `src/marketmind/llm_client.py` |
| Guardrails and threat analysis | `src/marketmind/guardrails.py`, `src/marketmind/safety.py`, `docs/THREAT_MODEL.md` |
| Memory and lessons | `src/marketmind/memory_store.py`, `docs/MEMORY_POLICY.md` |
| Evaluation and experiment results | `docs/EVALUATION_PROTOCOL.md`, `docs/EVALUATION_REPORT.md`, `docs/EXPERIMENT_RESULTS.md`, `scripts/eval/experiments/` |
| Deployment and setup | `docs/SETUP.md`, `docker-compose.yml`, `.github/workflows/ci.yml` |

For viva preparation, trace one example request through the graph, name each
tool it uses, explain which decision belongs to code/model/person, and be ready
to state one measured benefit and one important limitation.

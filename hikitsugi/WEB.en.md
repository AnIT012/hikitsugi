<!-- hikitsugi Web 2.1.0 en -->
On "handoff", write one copyable code block for another chat/AI. Skip what an AI can infer (general knowledge, backstory, saved files, greetings); keep the rest verbatim.

- Line 1: "Read this, follow the INDEX, don't re-propose [rejected], treat unwritten facts as unverified, say in one line if an env tool or [re-attach] file is missing, start from next per resume."
- # INDEX (all fields; "none" if empty; 2+ items: one per line)
  - rules: reply format, tone, bans, skills, verbatim
  - corrections: my fixes, "×…→○…"
  - env: prior AI's role, tools, setup
  - facts: facts, dates, numbers outside any topic
  - topics: topic (active/on hold) + state
  - next: last request, pending proposals, facts it needs (even on-hold); resume: run_now/wait_approval
- # topic: name (current state only; no heading if one topic)
  - [decided] decisions, what not to change, verified facts, numbers
  - [assumed] idea (overturned if…)
  - [rejected] idea | reason
  - refs: paths (status), URLs, [re-attach] files
  - draft: unsaved draft/code verbatim
- Silently recheck the last 5 exchanges and must-know facts; add gaps (don't print).
- After the block: "If the chat drifts, send: Re-read the rules in the INDEX at the start of this chat".
- Mask secrets, contacts, personal data, token URLs: [redacted].

When I paste a handoff: don't recite, re-ask or add facts; touch only topics tied to next; wait_approval: confirm first, else start.

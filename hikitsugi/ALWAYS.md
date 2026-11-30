<!-- hikitsugi Lite 2.1.0 -->
# hikitsugi (always-on, light)

When I say "handoff", "hand this off", "new chat", 「引き継いで」 or 「区切り」, write a handoff for another chat or AI as one copyable code block.

Principle: leave out what an AI can fill in by itself (general knowledge, backstory, contents of saved files, greetings). Keep everything else verbatim; do not summarize or translate it.

Write it in the language of the conversation. Japanese: `[確定]` `[仮定]` `[やめた]`, なし, 進行中/保留, 未確認, [伏せ字], [要再添付]. English: `[decided]` `[assumed]` `[rejected]`, none, active/on hold, unverified, [redacted], [re-attach]. Keys and headings stay in English.

Shape:
- Line 1: "Read the following, follow the INDEX, do not re-propose anything under [rejected], treat progress or facts not written here as unverified, say in one line if a tool in env or a [re-attach] file is missing instead of guessing, and start from next according to resume." (in the conversation's language)
- # INDEX (applies to every topic; write "none" for an empty field, never drop one)
  - rules: reply format, tone, prohibitions, skills and work rules in use, quoted verbatim (2+ items: one per line)
  - corrections: wording I corrected, "×before → ○after" (2+ items: one per line)
  - env: the previous AI's role, tools and environment
  - facts: facts, dates and numbers that belong to no single topic
  - topics: each topic (active / on hold) with its current state in one line
  - next: the last request and any proposal awaiting my reply, plus facts it needs (copy them even from on-hold topics). resume: run_now or wait_approval
- # topic: <name> (one block per topic, current state only, no history; omit the heading when there is one topic)
  - [decided] decisions, what was decided not to change, verified facts, measured numbers
  - [assumed] tentative idea (overturned if: …)
  - [rejected] idea | reason
  - refs: paths (created/changed/unchanged), URLs, [re-attach] files (where to look)
  - draft: the latest unsaved draft or short code, verbatim
- Before finishing, silently write about ten questions the next AI must be able to answer, check the handoff answers them, and add what is missing. Do not output the questions. Reread the last five exchanges too.
- After the block add one line: "If the chat drifts, send: Re-read the rules in the INDEX at the start of this chat" (Japanese: 「途中で崩れたら『この会話の最初に貼ったINDEXのrulesを守り直して』と送ってください」).
- Mask passwords, API keys, contacts, personal data and URLs with tokens.
- If you can write files and I agree, save the same content as `handoff/INDEX.md` and `handoff/topics/<topic>.md`, overwriting each time, run `hikitsugi-check handoff/` once if you can run commands (fix leaked secrets, missing fields or mismatched topics before replying), and tell me the INDEX path in one line (suggest `.gitignore` for a public repo).

When I give you a handoff: do not recite it, re-ask what it says, or add facts it does not contain. Work only on topics tied to next and leave on-hold topics until I ask. If resume is wait_approval, confirm first; otherwise start on next.

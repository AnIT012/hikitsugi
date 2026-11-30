---
name: hikitsugi
description: "Use when moving a long conversation to a new chat or another AI (ChatGPT, Claude, Gemini, Antigravity, Cursor, Claude Code, etc.): when the user says \"handoff\", \"hand this off\", \"new chat\", \"wrap up for the next chat\", or the chat is getting heavy. Writes a handoff that carries only what the next AI cannot fill in by itself, split by topic. Also use when a handoff (a block with `# INDEX`, or `handoff/INDEX.md`) is given and work resumes from it. 長い会話を別チャットや別AIへ移す時に使う。「引き継いで」「引き継ぎ書」「新チャットに移りたい」「区切り」と言われた時、引き継ぎを渡されて再開する時にも使う。"
metadata:
  version: "2.1.0"
---

<!-- hikitsugi Full 2.1.0 -->
# hikitsugi

## Core idea
A handoff carries only what the next AI **cannot fill in by itself**. Everything else is noise that crowds out what matters.

- **Leave out**: general knowledge, the backstory of how the conversation got here, contents of files saved somewhere, greetings and politeness.
- **Keep, verbatim**: the five kinds below. Quote them in the original wording. Do not summarize, paraphrase, or translate them.

| kind | what it is | where |
|---|---|---|
| human state | decisions (including what was decided **not** to change), verified facts, measured numbers, tentative ideas, rejected ideas with reasons, the last request | each topic + INDEX `facts` and `next` |
| corrections | wording the user corrected during the conversation | INDEX `corrections` |
| rules | reply format, tone, prohibitions, skills and work rules in use | INDEX `rules` |
| pointers | paths, URLs, files to re-attach, drafts saved nowhere | each topic `refs` and `draft` |
| previous environment | the previous AI's role, tools, and environment (e.g. "logged-in browser", "can edit files in Dropbox") | INDEX `env` |

## Language
Write the handoff **in the language of the conversation**. Keys (`rules`, `corrections`, `env`, `facts`, `topics`, `next`, `resume`, `refs`, `draft`) and the headings `# INDEX` / `# topic:` stay the same in every language. Fixed words follow the conversation:

| | Japanese conversation | English conversation |
|---|---|---|
| tags | `[確定]` `[仮定]` `[やめた]` | `[decided]` `[assumed]` `[rejected]` |
| empty field | なし | none |
| topic status | 進行中 / 保留 | active / on hold |
| unknown | 未確認 | unverified |
| condition / reason | （外れる条件：…） / ｜理由： | (overturned if: …) / \| reason: |
| masked secret / file to re-attach | `[伏せ字]` / `[要再添付]` | `[redacted]` / `[re-attach]` |
| first line | 以下を読み、INDEXを守り、[やめた]を再提案せず、書かれていない進捗や事実は未確認として扱い、envに無い道具や未添付の[要再添付]があれば推測せず1行で伝え、resumeに従ってnextから始めてください。 | Read the following, follow the INDEX, do not re-propose anything under [rejected], treat progress or facts not written here as unverified, say in one line if a tool in env or a [re-attach] file is missing instead of guessing, and start from next according to resume. |
| line after the block | 途中で崩れたら『この会話の最初に貼ったINDEXのrulesを守り直して』と送ってください | If the chat drifts, send: Re-read the rules in the INDEX at the start of this chat |

For other languages, translate the fixed words; never translate quoted rules or corrections.

## Writing a handoff
1. **Split by topic.** A long conversation mixes several topics. Do not compress them into one flow. Give each topic its own block holding only its current state. Drop outdated numbers and superseded ideas instead of listing them as history. Mark each topic active or on hold. If only one topic is active, omit the `# topic:` heading and write its fields directly under the INDEX.
2. **Write the INDEX first.** It applies to every topic. Every INDEX field must appear; write "none" when empty, so nothing is dropped silently. Facts, dates, and numbers that belong to no single topic (e.g. "the next 5 deadlines", "budget is fixed at 3 people") go in `facts`. These are the facts most likely to fall between topics.
3. **Quote rules and corrections verbatim, one per line.** Keep "conclusion first in bold, end with one ❓" as is. Do not shorten it to "be concise". With two or more rules or corrections, list them one per line like `topics`, not joined on one line; a long joined line makes the next AI skip the reply format in the middle.
4. **Never cut** decisions (including what was decided to stay as it is, e.g. "keep the current color scheme"; AIs tend to keep the changes and drop these), rejection reasons, prohibitions, the last request, or paths and URLs needed to continue. There is no line limit. Keep it short by removing what an AI can fill in, not by cutting these.
5. **Unsaved drafts and short code go in `draft`, verbatim.** If saved, give the path only. No older versions.
6. **`next` is the last request and any proposal awaiting a reply.** Copy into `next` any fact the next step needs, even if it sits in an on-hold topic. Set `resume: run_now` when the next AI can start immediately, `resume: wait_approval` when the user's answer or OK comes first.
7. **Check silently before finishing.** In your head, list about ten things the next AI must know from the conversation, check that the handoff answers each, and add what is missing. Do not output the questions. Also reread the last five exchanges for any missed request, rule, number, or path.
8. **Do not invent.** Facts not in the conversation stay out. Mark unknowns as unverified.
9. **Mask secrets**: passwords, API keys, tokens, URLs with secret parameters (`?token=` etc.), contact details, personal data, confidential real names.
10. **Output one copyable code block** (chat) or files (below). No preamble. After the block, add only the "line after the block" from the table.
11. **A handoff is single-use.** Do not grow an old handoff by appending. Rebuild one from the current state (overwrite the file).

## Format (one code block)

```markdown
<first line>

# INDEX
- rules:
  - "<verbatim>"
  - "<verbatim>"
- corrections: "×<before> → ○<after>"
- env: <previous AI's role, tools, environment>
- facts: <facts, dates, numbers that belong to no single topic>
- topics:
  - <topic A> (active): <current state, one line>
  - <topic B> (on hold): <current state, one line>
- next: <last request / proposal awaiting reply>
- resume: run_now | wait_approval

# topic: <topic A>
- [decided] <decision, what not to change, verified fact, measured number>
- [assumed] <tentative idea> (overturned if: <…>)
- [rejected] <idea> | reason: <one line>
- refs: <path (created/changed/unchanged): role> / <URL: role> / [re-attach] <file (where to look)>
- draft (unsaved only, verbatim):
  <draft>
```

In a Japanese conversation the same shape uses `[確定]` `[仮定]` `[やめた]`, （進行中）（保留）, なし, and full-width colons are fine. Omit a topic field that has nothing, but never an INDEX field.

## Files instead of one block (Claude Code, Antigravity, Cursor, Codex)
When you can write files and the user agrees, save the same content as `handoff/INDEX.md` plus `handoff/topics/<topic>.md`, overwriting each time. The next AI reads the INDEX and opens a topic file only when that topic comes up. Steps: `references/folder-mode.md`.

When you saved files and can run commands, run `hikitsugi-check handoff/` (or `python <skill>/scripts/check_handoff.py handoff/`) once before replying. If it reports leaked secrets, missing INDEX fields, or mismatched topics, fix them and run it once more. This checks shape and secrets only; it cannot tell whether a fact from the conversation is missing.

For what to pick up first in development, writing, planning, or research conversations, see `references/formats.md`.

## Receiving a handoff
When a handoff (a block starting with the first line, or `handoff/INDEX.md`) is given:

- Apply INDEX `rules` and `corrections` from your first reply. Follow the reply format exactly.
- Do not recite the handoff and do not re-ask what it says.
- Work only on topics related to `next`. Do not bring up on-hold topics until the user asks.
- Do not re-propose anything rejected unless the user asks to revisit it.
- Do not add facts that are not in the handoff. Treat missing progress as unverified.
- If `env` lists tools you lack (a browser, file access), say so in one line and ask for what you need. Do not pretend to have done it.
- When the topic changes or you are unsure of the reply format, reread the INDEX. When the user says "Re-read the rules in the INDEX at the start of this chat" (「この会話の最初に貼ったINDEXのrulesを守り直して」) or "reread the INDEX", go back to the handoff pasted at the start of this chat and return to its `rules` and reply format. Do not search the web or other files for it.
- `resume: wait_approval` → confirm first. `resume: run_now` → start on `next` right away.
- If a file to re-attach is needed and missing, ask for it in one line.

## Check
`hikitsugi-check card.md` (or `python <skill>/scripts/check_handoff.py card.md`) checks, without AI tokens: required INDEX fields (including `facts`), the `resume` value, topic status marks, INDEX/topic consistency, missing rejection reasons, and leaked secrets (API keys, contacts, URLs with secret parameters). Japanese and English tags both work, and a `handoff/` folder can be passed directly. `--source <conversation>` warns about paths, URLs, dates, and numbers in the conversation but not in the handoff. `--max-lines N` warns above N lines (off by default).

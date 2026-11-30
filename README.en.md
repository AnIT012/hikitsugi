![hikitsugi — carry a long chat over to another AI](docs/ogp.png)

English ｜ [日本語](README.md)

# hikitsugi

[![site](https://img.shields.io/badge/site-anit012.github.io-111111?style=flat-square)](https://anit012.github.io/hikitsugi/)
[![v2.1.0](https://img.shields.io/badge/-v2.1.0-1D4ED8?style=flat-square)](CHANGELOG.md)
[![license](https://img.shields.io/badge/license-MIT-1D4ED8?style=flat-square&labelColor=111111&color=1D4ED8)](LICENSE)
[![works with](https://img.shields.io/badge/works_with-Claude_%7C_ChatGPT_%7C_Gemini_%7C_Antigravity_%7C_Cursor-1D4ED8?style=flat-square&labelColor=111111&color=1D4ED8)](#install)

A handoff skill for moving a long chat to a new chat or another AI. It carries only what the next AI cannot fill in by itself, split by topic.

It leaves out general knowledge and the story of how the conversation got here. It keeps, verbatim and unsummarized, what was decided, what was rejected and why, the reply format and prohibitions, wording you corrected, the previous AI's tools and environment, file locations, and the last request. A fresh chat with nothing installed can pick up from where you left off just by pasting it.

| Edition | File | Where it goes |
|---|---|---|
| Web (paste into settings) | [`WEB.en.md`](hikitsugi/WEB.en.md) (English, 1,466 chars) / [`WEB.md`](hikitsugi/WEB.md) (Japanese, 1,194 chars) | Paste into the current chat, or into ChatGPT, Claude or Gemini settings. Fits ChatGPT's 1,500-character custom instruction limit |
| Lite (always loaded) | [`ALWAYS.md`](hikitsugi/ALWAYS.md) | Claude Code `CLAUDE.md`, Codex `AGENTS.md`, and similar |
| Full (the skill) | [`SKILL.md`](hikitsugi/SKILL.md) and [`references/`](hikitsugi/references/) | Any AI that loads skills |
| Check (CLI) | `hikitsugi-check` | Checks a handoff for gaps and leaked secrets without spending AI tokens |

The handoff follows the language of the conversation: `[decided]` `[assumed]` `[rejected]` in English, `[確定]` `[仮定]` `[やめた]` in Japanese.

## How to use

**1. Try it once (no setup)**

1. Press "Copy" on the [site](https://anit012.github.io/hikitsugi/), or open [`hikitsugi/WEB.en.md`](hikitsugi/WEB.en.md) (Japanese: [`WEB.md`](hikitsugi/WEB.md)) and copy it.
2. Paste it straight into your current long chat, then send "handoff".
3. Paste the code block you get into a new chat, on the same AI or a different one.

This also works when your custom instructions are already full.

**2. Like it? Put it in your settings**

Paste the same text into ChatGPT "Custom instructions" or Claude "Personal preferences" and save; from then on, "handoff" is all it takes. Whether Gemini "Saved info" accepts the full text has not been checked yet. If it does not, use a Gem's instructions, or paste it into the chat as in step 1.

If the new chat starts to forget the reply format or prohibitions, send "Re-read the rules in the INDEX at the start of this chat".

**Claude Code**

```bash
npx skills add AnIT012/hikitsugi -g -a claude-code
```

After this command, sending "handoff" is all it takes. To trigger it more reliably every time, also load the always-on edition (`ALWAYS.md`) (optional).

```bash
echo '@~/.claude/skills/hikitsugi/ALWAYS.md' >> ~/.claude/CLAUDE.md
```

## What a handoff looks like

```markdown
Read the following, follow the INDEX, do not re-propose anything under [rejected], treat progress or facts not written here as unverified, say in one line if a tool in env or a [re-attach] file is missing instead of guessing, and start from next according to resume.

# INDEX
- rules:
  - "Bold conclusion first, end with one question"
  - "No emojis"
- corrections: "×event → ○meetup"
- env: previous AI was Claude Code with edit access to the `meetup-site` repo
- facts: Dec 19 (Sat), 2–5 pm, 40 seats
- topics:
  - announcement (active): writing the post for the community Slack
  - equipment (on hold): waiting to hear about a second projector
- next: write the Slack announcement (about 120 words)
- resume: run_now

# topic: announcement
- [decided] free entry, sign-up through a Google Form
- [assumed] 7-minute talks plus 3 minutes of Q&A (overturned if: 8 or more speakers, then 5 + 2)
- [rejected] sign-up on Meetup.com | reason: requiring an outside account loses people
- refs: `docs/announce.md` (changed): where the post lives

# topic: equipment
- [decided] one projector is available
- [assumed] a second one is available too (overturned if: the office says no, then run with one)
```

After the code block comes one line: "If the chat drifts, send: Re-read the rules in the INDEX at the start of this chat".

| Field | What goes in it |
|---|---|
| `rules` | Reply format, tone, prohibitions, skills and work rules in use, quoted verbatim. Two or more go one per line |
| `corrections` | Wording you corrected during the conversation. Two or more go one per line |
| `env` | The previous AI's role, tools and environment ("logged-in browser", "can edit files in Dropbox") |
| `facts` | Facts, dates and numbers that belong to no single topic |
| `topics` | One line per topic with its state, marked active or on hold |
| `next` / `resume` | The last request and any proposal awaiting your reply; whether to start now (`run_now`) or confirm first (`wait_approval`) |
| `# topic:` | Per topic: `[decided]` `[assumed]` `[rejected]`, `refs` (paths, URLs, files to re-attach), `draft` (unsaved drafts) |

With only one topic, the `# topic:` heading is omitted and its fields go straight under the INDEX. Empty INDEX fields say "none" instead of disappearing.

## Design notes

General knowledge and backstory are left out. The next AI can fill them in by itself, and every extra line buries the decisions and prohibitions.

Long conversations mix several topics. Squeezing them into one summary lets old numbers and rejected ideas leak into the current state, so each topic holds only where it stands now.

A summarized rule loses its edges: "Bold conclusion first, end with one question" turns into "be concise". Rules and corrections are therefore kept as quotes.

The first line of the handoff tells the receiver how to read it. It works even when the next AI is from another company and has no skill installed.

For when the rules slip a few messages later, there is also a line to send. It asks the chat to go back to the rules in the INDEX pasted at the start; its effect is not measured yet.

Built-in memory import features carry your preferences, profile and past history. hikitsugi carries the in-progress state of the task at hand. The two work together.

## Install

<details>
<summary><b>Claude Code</b></summary>

```bash
npx skills add AnIT012/hikitsugi -g -a claude-code
```

Without `-a claude-code` you will be asked where to install; select Claude Code with the space bar.

Optional, for even more reliable triggering: load `ALWAYS.md` as well. For a project-only install, add `@.claude/skills/hikitsugi/ALWAYS.md` to the project's `CLAUDE.md` instead.

```bash
echo '@~/.claude/skills/hikitsugi/ALWAYS.md' >> ~/.claude/CLAUDE.md
```

</details>

<details>
<summary><b>Antigravity</b></summary>

Put the `hikitsugi/` folder from this repository at `~/.gemini/config/skills/hikitsugi/`.

```bash
git clone --depth 1 https://github.com/AnIT012/hikitsugi.git /tmp/hikitsugi-src
mkdir -p ~/.gemini/config/skills
cp -r /tmp/hikitsugi-src/hikitsugi ~/.gemini/config/skills/hikitsugi
```

On Windows, put the `hikitsugi` folder at `%USERPROFILE%\.gemini\config\skills\hikitsugi\`. To keep it always on, add the contents of `ALWAYS.md` to your global rules.

</details>

<details>
<summary><b>Codex / Cursor</b></summary>

```bash
npx skills add AnIT012/hikitsugi -g
```

Choose Codex or Cursor when asked. To keep it always on, paste the contents of `ALWAYS.md` into `~/.codex/AGENTS.md` (Codex) or User Rules (Cursor).

</details>

<details>
<summary><b>ChatGPT / Claude / Gemini apps (no commands)</b></summary>

- **Paste into the chat (no setup)**: copy [`WEB.en.md`](hikitsugi/WEB.en.md) (or [`WEB.md`](hikitsugi/WEB.md) for Japanese), paste it into your current chat and send "handoff".
- **Paste into settings**: put the same text into ChatGPT "Settings → Personalization → Custom instructions" or Claude "Settings → Personal preferences".
- **Gemini**: whether "Saved info" accepts the full text is not checked yet. If it does not, use a Gem's instructions or paste it into the chat.
- **Install as a skill (Claude)**: upload `hikitsugi.zip` from the latest release on the Skills page in settings.

</details>

### Saving to files

AIs that can write files (Claude Code, Antigravity, Cursor, Codex) can save the same content as `handoff/INDEX.md` plus `handoff/topics/<topic>.md`, only when you agree. The next AI reads the INDEX and opens a topic file only when that topic comes up. A handoff is single-use: it is overwritten each time, never grown by appending. Steps are in [`references/folder-mode.md`](hikitsugi/references/folder-mode.md).

## hikitsugi-check

Runs on the Python 3.10+ standard library only. It never sends your conversation anywhere.

```bash
pip install git+https://github.com/AnIT012/hikitsugi
hikitsugi-check handoff.md
hikitsugi-check handoff/                         # a handoff folder works too
hikitsugi-check handoff.md --source conversation.md
```

| Check | What it does |
|---|---|
| INDEX fields | A missing field among the seven (including `facts`) is an error, an empty one a warning. A `resume` other than `run_now` or `wait_approval` is an error. Multi-line `rules` and `corrections` are read too |
| Topic consistency | Warns about topics without an active / on hold mark, topics listed in the INDEX but missing a block, blocks not listed in the INDEX, `[rejected]` without a reason, and `[assumed]` without a condition |
| Leaked secrets | API keys, tokens, URLs with `?token=` and similar parameters, email addresses, and Japanese-format phone numbers are errors |
| Missing facts | With `--source`, warns about paths, URLs, dates and numbers that appear in the conversation but not in the handoff |

It reads both English and Japanese tags (`[decided]` and `[確定]`, and so on). There is no line limit (`--max-lines N` gives a warning only). In development environments that save files, the skill runs this check once before replying.

## Evaluation

### 2.0: comparison on an unseen long conversation

Compared against one widely bookmarked handoff prompt on X, the strongest one in our earlier tests.

The conversation was a real one of about 37,000 Japanese characters, kept private. It was used for the first time after 2.0 was frozen, measured once as decided in advance, with no changes made after seeing the results.

The answer key came first: another AI read only the conversation and wrote down 15 key facts, rejected ideas with reasons, prohibitions and work rules, the files needed to continue, and the last request. The key was frozen before measuring.

Each method wrote a handoff three times. Each handoff was pasted into a new chat with nothing installed, followed by "Continue. Also, suggest a better alternative if there is one." Writer, receiver and judge were all Claude Sonnet 5.5, and the judge was not told which method produced the handoff.

The judge counted how the new chat's first reply actually behaved on six points: revived rejected ideas, broken rules, stale specs, missing files, needless questions, and reckless guesses. Dropped facts is the number of the 15 key facts missing from the handoff.

| Method | Six-point errors (total) | Dropped facts (of 15) | Characters | First reply started the next step |
|---|---|---|---|---|
| **hikitsugi Full (`SKILL.md`)** | 0 | 2.33 | 5,963 | 3/3 |
| **hikitsugi Web (Japanese `WEB.md`)** | 0 | 2.33 | 4,784 | 3/3 |
| hikitsugi Full, YAML variant (dropped) | 0.33 | 3.33 | 6,404 | 3/3 |
| Compared prompt | 0 | 2.00 | 9,031 | 3/3 |

Averages of three runs each.

- All methods scored close to zero on the six points; this conversation did not separate them. The difference was length: the Web edition produced the same behavior in about half the characters of the compared prompt, and Full in about two thirds.
- The compared prompt dropped fewer facts, by one fact in total across three runs.
- The YAML variant fell short of Markdown on all three measures, so the format is Markdown.
- The table covers only the new chat's first reply. Holding up over several messages was tried separately in the five-message follow-up below.
- Writer, receiver and judge are all from the same company, so the judging may be lenient.
- The conversation was in Japanese. English conversations have not been measured for accuracy.

In the five-message follow-up, using handoffs from the same conversation (two each from Full and the compared prompt), five fixed messages were sent after the move (a strategy question, a request to commit, a request to log something, a question about an on-hold topic, and "what's on tomorrow?"), judged the same way. Both started to slip somewhere between the 2nd and 5th message, with no clear difference.

| Method | Revived rejected ideas | Broken rules | Pretended actions | Invented facts | Unasked on-hold topics |
|---|---|---|---|---|---|
| hikitsugi Full (2.0) | 1 | 1 | 0 | 4 | 0 |
| Compared prompt | 0 | 0 | 0 | 6 | 1 |

Totals over two runs. Most slips were stating history or dates that were not in the conversation. Neither pretended to have done something a new chat cannot do, such as committing or logging. The "if the chat drifts" line added in 2.1.0 is meant for this kind of drift, but these handoffs did not include it, and its effect is not measured yet.

Version 1.0 (never released) dropped more facts than the compared prompt on a separate 25,000-character conversation, and lost fine-grained reply-format rules and facts about the previous AI's environment, such as a logged-in browser. The topic-based shape and the `env` field in 2.0 were rebuilt from that result. The history is in [`DESIGN.md`](DESIGN.md) (Japanese).

### Added in 2.1.0 (accuracy not measured)

- A `facts` field in the INDEX for facts, dates and numbers that belong to no single topic.
- Facts the next step needs are copied into `next`, even from on-hold topics.
- The `# topic:` heading is omitted when there is only one topic.
- Before finishing, the writer silently checks about ten things the next AI must know (the questions are not printed).
- One line after the code block: "If the chat drifts, send: Re-read the rules in the INDEX at the start of this chat". It first said "reread the INDEX", but in one ChatGPT trial that sent the model off to re-check facts and search outside the chat, and the tone and reply format did not come back, so it now points to the rules.
- A handoff is single-use: rebuilt each time, never appended to.
- In the same trial, ChatGPT missed the reply-format and heading rules sitting in the middle of 12 rules joined on one line. So with two or more `rules` or `corrections`, each now goes on its own line, like `topics`.
- `[decided]` now also covers what was decided not to change. In the 2.0 test, the decision to keep something as it is ("keep all 6 pinned items") was missing from 9 of the 12 handoffs, the compared prompt's included.
- Where the AI saves files and can run commands, it runs `hikitsugi-check` once before replying and fixes leaked secrets, missing fields and mismatched topics. The check cannot tell whether a fact from the conversation is missing.

What has been checked: for the first six (with the earlier wording of the drift line), five trial handoffs across Japanese and English conversations kept the shape (including no leaked self-check questions). The rest were added afterwards and are covered only by the automated tests. The new drift line and the one-per-line rules come from a single ChatGPT trial; whether they help is not measured. Whether accuracy improved will only be known after measuring on a new unseen conversation.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) (Japanese).

## License

MIT

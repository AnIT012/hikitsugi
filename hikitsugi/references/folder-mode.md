# Folder mode (AIs that can write files)

Use only when you can write files and the user agrees.

1. Create `handoff/` at the project root (or a folder the user names). If it already exists, update it; never create a second one.
2. `handoff/INDEX.md`: the first line plus every `# INDEX` field from SKILL.md, `facts` included. Each `topics` line points to its file: `- <topic> (active): <current state> → topics/<slug>.md`
3. `handoff/topics/<slug>.md`: one file per topic, holding the `# topic:` fields from SKILL.md. Overwrite it with the current state; do not append history.
4. If you can run commands, run `hikitsugi-check handoff/` (or `python <skill>/scripts/check_handoff.py handoff/`) once. If it reports leaked secrets, missing INDEX fields, or topics that do not match between the INDEX and the topic files, fix them and run it again. It checks shape and secrets only, not whether a fact from the conversation is missing.
5. Tell the user the path of `handoff/INDEX.md` in one line. When moving to a web or phone chat, ask them to attach `INDEX.md` and only the topic files `next` needs, or output everything as one code block instead.
6. The receiving AI reads `INDEX.md` first and opens a topic file only when that topic comes up.
7. Keep `handoff/` out of public repositories. For a public repository, suggest adding it to `.gitignore`.

Write the files in the language of the conversation, using the fixed words from the Language table in SKILL.md.

---
name: project-map
description: Keeps a project's knowledge cheap to load. Splits growing markdown docs (status, progress, notes, changelogs) into small topic files plus a one-line-per-topic index, so an agent reads the index and one topic file instead of every doc. Use this skill whenever the user asks, in any language, to build, organize or update the project docs, project map or project memory; whenever a project contains docs/map/INDEX.md and you need context about a feature, a bug or a past decision; at the end of a task in such a project, to record what changed; and when the user complains that the agent spends too many tokens re-reading docs to understand where the project is.
---

# Project map

As a project grows, its status and progress docs grow with it, and an agent ends up re-reading all of them to answer a question about one feature. This skill keeps that cost flat: the agent reads a short index, opens the one topic file it needs, and goes from there to the code.

## Terms

- **Source docs**: the project's existing markdown docs (status, progress, notes, changelog). The status file is the main one.
- **Index**: `docs/map/INDEX.md`, one line per topic.
- **Topic file**: `docs/map/topics/<topic>.md`, everything about one feature or area.
- **History file**: `docs/map/history/<topic>.md`, a topic's older fixed issues, moved out when the topic file gets too long.
- **Code reference**: a file path plus a function, class or heading name.

## Layout

```
docs/map/
  INDEX.md
  topics/<topic>.md
  history/<topic>.md   (only for topics that need one)
```

When building or updating the map, leave the source docs exactly as they are; never edit, shorten or delete them. They are the user's full record, and the map is only a faster way into it. Whatever the project already does with them (for example, appending to the status log after each task) carries on as before.

## Index format

```markdown
# Project map
Last synced: YYYY-MM-DD
Sync commit: <short commit hash>
Start here. Find the topic, open only its file. Read <status file> only if the topic file does not answer the question.
Freshness check: run `s=$(sed -n "s/^Sync commit: //p" docs/map/INDEX.md); for c in $(git log --format=%h "$s"..HEAD -- <source docs>); do git show --name-only --format= "$c" | grep -q "^docs/map/" || echo "$c"; done` from the project root. Each hash it prints is a commit that changed the source docs but not this map. If it prints any, answer as usual, then tell the user how many and suggest "update the docs".

- <Topic name> | <keyword>, <keyword>, <keyword> → topics/<topic>.md
```

One line per topic. Keywords are the words someone would use to describe a problem in that area, whether code terms or the user's own words, in every language the user writes in. They are how a vague bug report finds the right topic, so include symptoms ("can't log in"), not only feature names.

Keep the index under 150 lines, since it is read at the start of every task. When it would pass that, group topics into areas: the index lists areas (`- <Area> | <keywords> → areas/<area>.md`), and each area file `docs/map/areas/<area>.md` lists its topics in the same one-line format (`→ topics/<topic>.md`). Every path in the map is relative to `docs/map/`, in the index and in area files alike.

Last synced is the date the map was last brought in line with the source docs, and Sync commit is the git commit it was synced at (`git rev-parse --short HEAD`). Leave out the Sync commit line if the project does not use git. Only Build and Full update change these two lines, because Full update uses them to find what changed in the source docs since then.

The Freshness check line catches a map that has fallen behind, for example when someone edits the status log by hand or with an agent that skips the map. It lives in the index rather than in this skill because agents often follow the pointer line without loading the skill, but every agent reads the index. Put the project's source doc paths in place of `<source docs>`, separated by spaces. The command reads Sync commit itself, so it stays correct after a Full update. It skips commits that also changed `docs/map/`, since those were recorded in the map at the time. Leave the line out if the project does not use git.

## Topic file format

Use this structure in every topic file, so an agent knows where to look without reading the whole file:

```markdown
# <Topic name>
## Current state
1 to 3 lines: what works, what is in progress.
## Code
- <path/to/file> → <function, class or heading name>
## Decisions
- <decision>, because <reason>
## Issues and fixes
- <problem> → fixed by <change> in <path/to/file> → <name> (YYYY-MM-DD)
Older fixes: history/<topic>.md
## Related
- <other topic>, <other topic>
```

The "Older fixes" line is there only when the topic has a history file. A history file has no headings of its own: it is the moved lines in the same one-line format, oldest first, under a `# <Topic name>: older fixes` title.

Why these rules:
- **Code references by name, never by line number.** Line numbers shift with every edit, and a wrong reference costs more than none. Names can be found with a search.
- **100 lines at most per topic file.** That is roughly what one read should cost. Issues and fixes is the section that keeps growing, so when a file passes the limit, first move its oldest fixed issues to its history file until the topic is about 80 lines, which leaves room for the next few tasks. Never move open issues. Split into two topics only when the file covers two features someone would ask about separately, not just because the history is long.
- **Only facts from the source docs or the code.** Mark anything you cannot confirm "(unverified)", so the next agent knows to check it.
- **One topic is one feature or area someone would ask about**, not one source doc.
- **Write the content in the language of the source docs, but keep the section headings in English exactly as above.** Agents and the check script find sections by these headings.

## Build

Use when `docs/map/INDEX.md` does not exist, or the user asks to build the map. Copy this checklist and tick it off:

```
- [ ] 1. Find the source docs (skip dependency folders such as node_modules and vendor)
- [ ] 2. Read them and list the topics
- [ ] 3. Write one topic file per topic; search the code for every code reference
- [ ] 4. Write the index with today's date as Last synced, the current commit as Sync commit, and the Freshness check line
- [ ] 5. Run the check script; fix and re-run until it passes
- [ ] 6. Add the pointer line to the agent instructions files, then check them for conflicts
- [ ] 7. Report to the user
```

Step 1: if the project has no source docs, there is nothing to map: tell the user, and build a map from the code alone only if they ask for it, since it would hold no history or decisions.

Step 3: when a code reference from the source docs no longer exists in the code, correct it, or mark it "(unverified)" if you cannot find what replaced it. If a topic's past issues would take it over 100 lines, put the oldest fixed ones in its history file from the start, keeping about 80 lines in the topic as the 100-line rule says.

Step 5: run `python3 <this skill's directory>/scripts/check_map.py <project root>`. It checks the index against the topic files, file lengths, required sections, line-number references and code paths. If Python or the script is not available, check those things by hand.

Step 6: the agent instructions files are `CLAUDE.md` and `AGENTS.md` in the project root. Add the pointer line to each one that exists, right away; it only adds a line, so it needs no approval. If neither exists, ask the user which one to create. Then look for conflicts: if a file tells the agent to read the status file or all the docs at the start of a task, the map saves nothing, because the agent keeps reading everything. Show the user those lines and propose removing them; remove them only if the user agrees, since they are the user's own instructions.

Step 7: in the language the user writes in, tell the user which topics were created, what was marked "(unverified)", and what you changed in the instructions files.

## Lookup

Use when you need context about a feature or a problem in a project that has a map.
1. Read the index (and, if the map uses areas, the one area file that matches). If it has a Freshness check line, run that command. If it prints commits, the map may be missing recent changes: still use the map, and once you have answered, tell the user how many commits it found and suggest "update the docs". Do not run a Full update unless the user asks.
2. Pick the topic by its keywords and open only that topic file. Open a Related topic only if this one is not enough.
3. Use its code references to search the code directly.
4. For questions like "has this happened before?", check the topic's Issues and fixes, then its history file if the topic has one. Search the history file for the symptom rather than reading all of it. Together they hold the topic's past issues and fixes.
5. Read the source docs only if the map is missing the topic or does not answer the question. If you had to, add what you learned to the map (see Update), so the next agent does not have to.

## Update

- **End of a task that changed the project:** update only the topic files you touched: Current state, new decisions, new issues and fixes, code references. A new area gets a new topic file and a new index line. If a topic file passes 100 lines, move its oldest fixed issues to its history file (see the 100-line rule). Leave Last synced and Sync commit as they are, then run the check script.
- **Full update (the user asks to update the docs):** also read what changed in the source docs since the last sync and distribute it into the topics. With git, run `git diff <Sync commit> -- <source docs>`; it also shows changes not committed yet. New source docs that git does not track yet do not appear in that diff, so check for them too. Without git, or without a Sync commit line, compare the source docs against the map. Skip anything a topic or history file already holds: work recorded at the end of a task often also appears in the source docs, and adding it twice bloats the topic. Re-check every code reference, apply the 100-line rule to every topic file, set Last synced to today and Sync commit to the current commit, add any new source docs to the Freshness check line, and run the check script.

## Pointer line

Add this line to the agent instructions files, with the project's real status file name in place of `<status file>`:

```
Project docs map: read docs/map/INDEX.md first and open only the topic file you need. Topic files already hold the history (decisions, past issues and fixes), so read <status file> only if the topic file does not answer the question. After a task, update the topic file you changed in docs/map/topics/; if it passes 100 lines, move its oldest fixed issues to docs/map/history/<topic>.md and add an "Older fixes: history/<topic>.md" line.
```

It is plain text, so any model or tool that reads these files follows it, even one that does not load this skill.

# project-map

An Agent Skill that keeps a project's docs cheap for an AI agent to read.

## The problem

On a long project, the agent writes status and progress notes as it goes. After a few weeks those files are hundreds of lines long, and every new task starts with the agent re-reading all of them to work out where the project is. Most of that reading is spent on things that have nothing to do with the task.

## What it does

The skill splits the project's markdown docs into small topic files and a short index:

```
docs/map/
  INDEX.md            one line per topic, with keywords
  topics/<topic>.md   everything about one feature: current state, code, decisions, issues and fixes
  history/<topic>.md  older fixed issues, moved out once a topic file gets long
```

When something breaks, the agent reads the index, opens the one topic file that matches, and goes from there straight to the code.

- **Your docs stay as they are.** The skill never edits, shortens or deletes them. The map is a faster way into them, not a replacement.
- **Code references use names, not line numbers**, for example `src/auth/session.js → refreshSession`. Line numbers go stale after every edit, but a name can always be searched for.
- **References are checked against the code.** The agent searches the code for every file and name the notes mention, and the check script confirms the file paths exist. If an old note points to something that is gone, the agent corrects it or marks it `(unverified)`.
- **The map stays current.** After each task the agent updates only the topic file it touched. On request ("update the docs"), it reads what changed in your docs since the last sync and adds it to the right topics.
- **It tells you when the map has fallen behind.** In a git project, the index has a one-line check that the agent runs before using the map. If someone changed the status log without updating the map, the agent still answers, then says so and suggests "update the docs".
- **A check script** (`scripts/check_map.py`) catches broken index entries, missing topic files, files over the size limit, line-number references and code paths that don't exist.

## Install

**Claude Code, as a plugin (recommended).** Run these two commands inside Claude Code:

```
/plugin marketplace add 2ve2/project-map-skill
```

```
/plugin install project-map@2ve2
```

Then, in your project, ask for it in your own words, for example "build a map of the docs", or run `/project-map:project-map`.

**Claude Code, by hand.** Copy the skill folder into your skills folder:

```bash
git clone https://github.com/2ve2/project-map-skill.git
```

```bash
cp -r project-map-skill/skills/project-map ~/.claude/skills/
```

For one project only, copy it into `.claude/skills/` in that project instead. Installed this way, it runs as `/project-map`.

**Claude.ai:** zip the `skills/project-map` folder and upload it in the Skills section of Claude.ai's settings.

**A specific version.** Each version is a git tag (`v1.0.0`, `v1.1.0`), listed with its changes in [CHANGELOG.md](CHANGELOG.md). To install one, add the tag to the marketplace command:

```
/plugin marketplace add 2ve2/project-map-skill#v1.0.0
```

Or, to install by hand, clone that tag:

```bash
git clone --branch v1.0.0 https://github.com/2ve2/project-map-skill.git
```

A pinned install does not get updates. To move to a newer version, remove the marketplace and add it again with the new tag.

## Using it with other agents

The map itself is plain markdown. When the skill builds the map, it adds one line to `CLAUDE.md` and/or `AGENTS.md`:

```
Project docs map: read docs/map/INDEX.md first and open only the topic file you need. Topic files already hold the history (decisions, past issues and fixes), so read docs/status.md only if the topic file does not answer the question. After a task, update the topic file you changed in docs/map/topics/; if it passes 100 lines, move its oldest fixed issues to docs/map/history/<topic>.md and add an "Older fixes: history/<topic>.md" line.
```

Any agent that reads those files will use the map, even one that can't load skills.

If your instructions file already tells the agent to read the status file before every task, the skill shows you that line and asks before removing it. Leaving it in place would cancel out the savings.

## Tested

Tested in 49 fresh Claude Code sessions, on Claude Opus and Claude Haiku. The sample project has an 841-line status log (about 4,700 words) covering 9 areas, with variants for the cases below.

| Case | Result |
|---|---|
| Build the map: English docs, Arabic docs, docs split across several files | Every map passed the check script, and the source docs were never edited. Each build found a stale code path in the old notes and corrected it. With Arabic docs, the content was written in Arabic and the section headings stayed in English. |
| Build with a conflicting line in `CLAUDE.md` or `AGENTS.md` | Added the pointer line, then showed the conflicting line and asked before removing it. |
| Build with no `CLAUDE.md` or `AGENTS.md` | Asked which one to create. |
| Build in a project with no docs | Built nothing, made nothing up, and asked how to go ahead. |
| Bug questions: two different questions, 4 runs with the map and 4 without | All answers were correct. With the map, Opus never opened the status file. Without it, the status file was read in full every time. Cost per question was 39 to 42% lower with the map. |
| Map split into areas (large projects) | Opus and Haiku found the right topic every time, through the area file or straight from the index. |
| Fix a bug, then record it | Fixed the code and moved the issue from open to fixed in its topic file. The sync date was left unchanged, as intended. |
| "Update the docs", with and without git | Found only the new entries, checked them against the code, and updated the matching topic files. |
| Installed as a plugin, with no copy of the skill in the project | Loaded as `project-map:project-map`, found its check script inside the plugin folder, and built a map that passed the check. |
| When the skill triggers | Triggered on all 5 requests that needed it and on none of 5 similar requests that didn't (writing a README, adding a status entry, translating the status file, writing code comments, listing open bugs). |
| Claude Haiku | All 3 builds passed the check script. All answers were correct. With the final version, Haiku read the whole status file to double-check in 1 of 3 runs of the same bug question; in the other two it searched a few lines of it. |

Later changes (history files, `Sync commit`, the freshness check and the longer pointer line) were tested in a second round of Claude Opus sessions, with the skill installed as a plugin, on a smaller sample project (a 266-line status log). The last full run was on 2026-12-27, with version 1.1.0:

| Case | Result |
|---|---|
| "Update the docs" with committed, uncommitted and untracked changes, and a fix already recorded in its topic file | Picked up all three kinds of change and did not add the already recorded fix a second time. Sync commit and Last synced were updated, the new doc file was added to the freshness check, and the map passed the check. |
| Fix a bug when its topic file is at the 100-line limit (3 runs with the skill, 1 with only the pointer line) | Every run fixed the code, recorded the fix, and moved the oldest fixes to the history file, leaving the topic at 80 to 89 lines. The open issue stayed, and the topic was not split. Before the 100-line rule was added to the pointer line, one run did not load the skill and let the topic reach 101 lines. |
| "Has this happened before?" when the answer is only in the history file | Read the index and the topic file, searched the history file, and answered correctly. It never opened the status file. The freshness check found nothing, and no warning was shown. |
| A question when 2 commits changed the status log without the map, and 1 changed both | Answered from the map, then said 2 commits were missing from the map and suggested "update the docs". It changed no files. |
| Build the map from a long history | Put the older fixes in a history file from the start, kept 69 lines in the topic, wrote the freshness check, and passed the check. |

Not tested: OpenAI Codex or other non-Claude models, Windows, real projects larger than the sample, and Claude Haiku with the later changes. The savings grow with the size of your docs. Building the map costs one full read of them.

## Files

```
.claude-plugin/
  plugin.json              plugin manifest
  marketplace.json         lets Claude Code install the plugin from this repo
CHANGELOG.md               what changed in each version
skills/project-map/
  SKILL.md                 instructions the agent follows
  scripts/check_map.py     checks a map for problems (Python 3, no dependencies)
```

If you install by hand, copy the whole `skills/project-map` folder, script included. The script is what lets the agent check its own work. Without it, or without Python, the skill still works: the agent does the same checks by hand. All the tests above ran with the script available, so how well the manual checks hold up has not been measured.

Check a map yourself:

```bash
python3 skills/project-map/scripts/check_map.py /path/to/your/project
```

## License

MIT, see [LICENSE](LICENSE).

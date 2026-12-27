# Changelog

The version is the `version` field in `.claude-plugin/plugin.json`. Claude Code uses it to tell that an installed plugin has an update.

## 1.1.0 (2026-12-27)

- The index has a new Freshness check line, a git command that lists commits that changed the source docs but not the map. When it finds any, the agent still answers from the map, then says how many commits it found and suggests "update the docs". The check lives in the index, not only in the skill, so agents that follow the pointer line without loading the skill run it too. Maps built with 1.0.0 work as before, without the check, until their next Build.
- The pointer line now includes the 100-line rule: past the limit, move the oldest fixed issues to the topic's history file. In testing, an agent that followed only the pointer line, without loading the skill, let a topic grow past 100 lines. Projects whose instructions file has the old pointer line can replace it with the new one from the README.
- When Build moves old fixes to a history file, it keeps about 80 lines in the topic, the same as the 100-line rule.

## 1.0.0 (2026-12-06)

First release: index and topic files, history files for older fixes, finding changes since the last sync by commit (`Sync commit`), the pointer line for `CLAUDE.md` and `AGENTS.md`, the check script, and Claude Code plugin packaging.

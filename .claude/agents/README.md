# Agents

| Agent | Use when |
|---|---|
| `phase-planner` | Deciding what to build next against the 2-week plan; returns a test-first plan, edits nothing |
| `research-log-scribe` | End of a session or Colab run; records metrics, decisions and failures in LOG.md and `.claude/` docs |

Agent memory is stored under `.claude/agent-memory/<agent>/`.

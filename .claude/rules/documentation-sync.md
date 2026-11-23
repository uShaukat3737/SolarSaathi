# Documentation Sync Rule

After implementing any day/milestone or significant feature, update all documentation to reflect the changes.

## Files to Check After Each Milestone

1. **LOG.md** — three lines: Done / Blocked / Next (plan's daily habit; feeds the write-up)
2. **README.md** — setup, Colab steps, run commands, verify section
3. **Architecture** (`.claude/common/architecture.md`) — module table, pipeline diagram, key files
4. **Design decisions** (`.claude/rules/design-decisions.md`) — rationale for new load-bearing choices and rejected options
5. **Experiments** (`.claude/common/experiments.md`) — datasets used, run settings, metrics, what was kept
6. **Project scope** (`.claude/rules/project-scope.md`) — move items from Remaining to Completed
7. **requirements.txt** — confirm nothing was added without approval
8. **Notebook** — `notebooks/train_classifier.ipynb` is the single copy; re-download from Colab and commit after editing there

## Sync Checklist

- [ ] LOG.md entry written
- [ ] README.md commands and steps still work
- [ ] architecture.md updated
- [ ] design-decisions.md updated
- [ ] experiments.md has the new numbers (validation and held-out test kept apart)
- [ ] project-scope.md status tables updated
- [ ] requirements.txt checked
- [ ] notebook committed

## Why This Matters

- The write-up (Day 13) is built from LOG.md and recorded results; missing numbers mean re-running Colab jobs on a limited GPU quota.
- Design decisions explain the "why" (dedup priority, epoch 8, detection vs segmentation) and stop regressions.
- Rejected datasets are recorded so they aren't recommended again.

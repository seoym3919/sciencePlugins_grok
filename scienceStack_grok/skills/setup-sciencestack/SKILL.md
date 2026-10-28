---
name: setup-sciencestack
description: Configure which Grok model scienceStack uses per role.
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /sciencestack:setup-sciencestack

Configure per-role model assignments in `~/.grok/rules/scstack-models.md` (a user-level rules file that Grok loads every session).

## Steps

1. **List available models** with `grok models`. Use those ids. Do not use Claude aliases such as `opus` or `sonnet`.
2. **Ask the user** to confirm or change the role assignments. The default is the session model for every role (`inherit`).
3. **Write `~/.grok/rules/scstack-models.md`** only after the user agrees. Example, when they want one pinned model:

```markdown
---
description: scienceStack per-role model configuration
---
# scienceStack model configuration
code_implementation: inherit
architecture_synthesis: inherit
theory_reviewer: inherit
numerical_auditor: inherit
fast_worker: inherit
```

4. **Use the mapping**: when `/sciencestack:science-mode` delegates, pass a role's model id to `spawn_subagent` only when the file names one. `inherit`, or a missing file, means leave `model` unset.

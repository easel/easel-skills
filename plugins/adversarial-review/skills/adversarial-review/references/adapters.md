# Optional Review Adapters

The core skill does not require DDx, Fizeau, Grok, or any specific harness. Use
these adapters only when the tool exists locally.

## Direct Harnesses

Use direct commands when available. Keep each reviewer independent and write
outputs to separate files.

```bash
grok -p "$(cat review-target.md)" > findings-grok.md
codex exec "$(cat review-target.md)" > findings-codex.md
claude -p "$(cat review-target.md)" > findings-claude.md
```

Grok also accepts a file prompt:

```bash
grok --prompt-file review-target.md > findings-grok.md
```

Adjust command flags for the local harness. The important constraints are:

- same target prompt;
- independent output files;
- no reviewer sees another reviewer's findings before its own pass.

## Fizeau Adapter

When Fizeau is available, use it for model routing or multi-agent execution if
that is the local project's preferred harness layer. Preserve the same output
contract and aggregation rules.

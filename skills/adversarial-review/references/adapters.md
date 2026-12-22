# Optional Review Adapters

The core skill does not require DDx, Fizeau, Grok, or any specific harness. Use
these adapters only when the tool exists locally.

## Direct Harnesses

Use direct commands when available. Keep each reviewer independent and write
outputs to separate files. Write the brief to `review-target.md` and require it
to exist and be non-empty before invoking any reviewer:

```bash
test -s review-target.md || { echo 'missing review brief' >&2; exit 1; }
```

Pass the brief through a prompt-file flag or stdin redirection rather than
interpolating its contents into the command line:

```bash
grok --prompt-file review-target.md > findings-grok.md
codex exec - < review-target.md > findings-codex.md
claude -p < review-target.md > findings-claude.md
```

Adjust command flags for the local harness. The important constraints are:

- same target prompt;
- independent output files;
- no reviewer sees another reviewer's findings before its own pass.

## Fizeau Adapter

When Fizeau is available, use it for model routing or multi-agent execution if
that is the local project's preferred harness layer. Preserve the same output
contract and aggregation rules.

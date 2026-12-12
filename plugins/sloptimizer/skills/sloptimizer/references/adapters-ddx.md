# Optional DDx Adapter

Use this only when the target repository has `.ddx/` and the `ddx` CLI is
available. Sloptimizer must still work without DDx.

## Useful DDx Checks

```bash
ddx doc prose <path>...
ddx doc prose --changed
```

## Adapter Rules

- Findings are advisory. Apply the ones that add clarity.
- Keep `ddx doc prose` findings and sloptimizer findings separate.

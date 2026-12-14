# skills-validator-lite vs skills-ref

`skills-ref` in [agentskills/agentskills](https://github.com/agentskills/agentskills) is the reference library for the specification. It also converts skills to prompt XML. This tool only validates, and is built for CI.

| | skills-validator-lite | skills-ref |
|---|---|---|
| Purpose | Linting in CI, pre-commit and local scans | Reference behaviour and `to-prompt` |
| Production use | Intended | Its README says it is for demonstration |
| Claude Code fields | Accepted and type-checked with `--profile claude-code` | Reported as unexpected |
| Folder checks | Links, length, bundled secrets, empty `scripts/` | Frontmatter only |
| Finding several skills | `scan` over the standard roots, with duplicate names | One path at a time |
| Output | text, json (schema 1), GitHub annotations | text |
| GitHub Action and pre-commit hook | Yes | No |
| Dependencies | PyYAML | click, strictyaml |

Use skills-validator-lite in CI and for scans of skill packs, especially with Claude Code fields. Use skills-ref for the spec authors' reference behaviour or its `to-prompt` generator.

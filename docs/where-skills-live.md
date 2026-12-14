# Where should agent skills live: .agents/skills or .claude/skills?

Put the real copy in `.agents/skills`. Codex, Cursor, Gemini CLI and OpenCode read that folder. Claude Code reads `.claude/skills`, so link or mirror it there. Other common roots are `.github/skills` and `.codex/skills`.

The risk of several roots is that one skill ends up in two of them, and an agent then loads both copies. Find that with:

```bash
uvx skills-validator-lite scan
```

`scan` looks in `.agents/skills`, `.claude/skills`, `.github/skills` and `.codex/skills` in your project and in your home folder, plus any `--root` you add (`--recursive` to look at any depth). It validates every skill it finds and reports a name found in two places as SV013. A symlink to the same folder is not counted twice.

# "Directory name 'x' must match skill name 'y'"

The folder name and the `name:` in the frontmatter must be the same. This tool reports it as SV004 with the line of the `name:`:

```
skills/orders-helper/SKILL.md:2: error SV004 Directory name 'orders-helper' must match skill name 'orders' (rename the folder or the name)
```

Fix it by renaming the folder or changing `name:`. Choose the name people should type, then make the other one match.

Both names are compared after Unicode NFKC normalisation, so `café` written with a combined accent and with a letter plus an accent mark count as equal. Everything else must match exactly, which also means lowercase only (SV003).

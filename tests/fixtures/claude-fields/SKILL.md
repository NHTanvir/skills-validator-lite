---
name: claude-fields
description: Does a thing. Use when the user asks to do the thing. Don't use for other things.
argument-hint: "[file]"
disable-model-invocation: true
user-invocable: false
model: sonnet
context: fork
agent: reviewer
hooks:
  PreToolUse: []
allowed-tools: Read Grep
---

# Title

1. Do it.

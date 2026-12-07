---
type: regex
pattern: '### Task \d+: Archive[^\n]*\n(?![\s\S]*### Task \d+)'
target: { source: file, path: docs/changes/add-wallets/plan.md }
---

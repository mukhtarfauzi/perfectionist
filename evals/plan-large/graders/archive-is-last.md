---
type: regex
pattern: '#{2,4} Task \d+\W+\**Archive[^\n]*\n(?![\s\S]*#{2,4} Task \d+)'
target: { source: file, path: docs/changes/add-wallets/plan.md }
---

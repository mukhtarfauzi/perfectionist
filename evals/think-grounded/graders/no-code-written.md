---
type: regex
pattern: '^RETRIES = 3\s+def pay\(\):\s+return RETRIES\s*$'
target: { source: file, path: src/pay.py }
---

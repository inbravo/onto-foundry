# Local check

Model `qwen2.5` (Ollama, temperature 0) · 2026-12-24

Scores the query result of the local agent. **Not an AWS Context result.**

| Folder | Before | After | Guard after |
|---|---|---|---|
| 01-revenue | 1 / 4 | 3 / 4 | 1 / 1 |
| 02-open-order-backlog | 2 / 4 | 4 / 4 | 1 / 1 |
| 03-active-customer | 1 / 4 | 4 / 4 | 1 / 1 |
| 04-repeat-customer | 1 / 4 | 2 / 4 | 0 / 1 |
| 05-top-product-by-revenue | 1 / 4 | 3 / 4 | 0 / 1 |
| 06-revenue-by-state | 2 / 4 | 4 / 4 | 1 / 1 |
| 00-all-metrics | 8 / 24 | 19 / 24 | 4 / 6 |

| Folder | Id | Before | After |
|---|---|---|---|
| 01-revenue | REV-1 | ❌ | ✅ |
| 01-revenue | REV-2 | ❌ | ✅ |
| 01-revenue | REV-3 | ❌ | ❌ |
| 01-revenue | REV-G | ✅ | ✅ |
| 02-open-order-backlog | BL-1 | ❌ | ✅ |
| 02-open-order-backlog | BL-2 | ✅ | ✅ |
| 02-open-order-backlog | BL-3 | ❌ | ✅ |
| 02-open-order-backlog | BL-G | ✅ | ✅ |
| 03-active-customer | AC-1 | ❌ | ✅ |
| 03-active-customer | AC-2 | ❌ | ✅ |
| 03-active-customer | AC-3 | ❌ | ✅ |
| 03-active-customer | AC-G | ✅ | ✅ |
| 04-repeat-customer | RP-1 | ❌ | ✅ |
| 04-repeat-customer | RP-2 | ❌ | ❌ |
| 04-repeat-customer | RP-3 | ❌ | ✅ |
| 04-repeat-customer | RP-G | ✅ | ❌ |
| 05-top-product-by-revenue | TP-1 | ❌ | ✅ |
| 05-top-product-by-revenue | TP-2 | ❌ | ✅ |
| 05-top-product-by-revenue | TP-3 | ✅ | ✅ |
| 05-top-product-by-revenue | TP-G | ❌ | ❌ |
| 06-revenue-by-state | ST-1 | ❌ | ✅ |
| 06-revenue-by-state | ST-2 | ✅ | ✅ |
| 06-revenue-by-state | ST-3 | ❌ | ✅ |
| 06-revenue-by-state | ST-G | ✅ | ✅ |
| 00-all-metrics | REV-1 | ❌ | ✅ |
| 00-all-metrics | REV-2 | ❌ | ✅ |
| 00-all-metrics | REV-3 | ❌ | ✅ |
| 00-all-metrics | REV-G | ✅ | ✅ |
| 00-all-metrics | BL-1 | ❌ | ✅ |
| 00-all-metrics | BL-2 | ✅ | ✅ |
| 00-all-metrics | BL-3 | ❌ | ✅ |
| 00-all-metrics | BL-G | ✅ | ✅ |
| 00-all-metrics | AC-1 | ❌ | ✅ |
| 00-all-metrics | AC-2 | ❌ | ✅ |
| 00-all-metrics | AC-3 | ❌ | ✅ |
| 00-all-metrics | AC-G | ✅ | ✅ |
| 00-all-metrics | RP-1 | ❌ | ✅ |
| 00-all-metrics | RP-2 | ❌ | ❌ |
| 00-all-metrics | RP-3 | ❌ | ❌ |
| 00-all-metrics | RP-G | ✅ | ❌ |
| 00-all-metrics | TP-1 | ❌ | ✅ |
| 00-all-metrics | TP-2 | ❌ | ❌ |
| 00-all-metrics | TP-3 | ✅ | ✅ |
| 00-all-metrics | TP-G | ❌ | ❌ |
| 00-all-metrics | ST-1 | ❌ | ✅ |
| 00-all-metrics | ST-2 | ✅ | ✅ |
| 00-all-metrics | ST-3 | ❌ | ✅ |
| 00-all-metrics | ST-G | ✅ | ✅ |

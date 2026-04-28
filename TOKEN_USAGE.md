# Token Usage Estimation

## Daily Breakdown (approximate)

| Agent | Task | Tokens In | Tokens Out | Total |
|-------|------|-----------|------------|-------|
| Deploy Agent | Docker compose generation | 50K | 20K | 70K |
| Deploy Agent | Nginx config + SSL steps | 30K | 10K | 40K |
| Monitor Agent | Health check + diagnosis | 20K | 5K | 25K |
| Monitor Agent | Recovery plan generation | 40K | 15K | 55K |
| Publish Agent | Article formatting (fastfish) | 60K | 25K | 85K |
| Publish Agent | Weixin publish flow | 50K | 20K | 70K |
| **Total per day** | ~10 autonomous runs | **250K** | **95K** | **345K** |

## Monthly Estimate

- **Conservative** (~10 runs/day): ~10M tokens
- **Typical** (~20 runs/day): ~20M tokens
- **Heavy** (~50 runs/day): ~50M tokens

> Actual consumption depends on: context length (logs/config files included), model choice (Claude Opus > GPT-4 > DeepSeek), and retry attempts.

# AI Prompt: Test Environment Setup Documentation

Companion resources for [AI Prompt: Test Environment Setup Documentation](https://qapractices.com/prompts/ai-prompt-test-environment-setup/).

## Contents

- `docker-compose.yml` — postgres 15.4, redis 7.2 and mailhog with health checks; ports offset +1000 to avoid collisions.
- `seed.sh` — runs migrations and loads the anonymized fixtures, then prints row counts.
- `verify.sh` — smoke check across all services; fails fast on the first problem.

## Usage

```bash
docker compose up -d
./seed.sh
./verify.sh
```

Fill secrets from your team vault — never commit real values.

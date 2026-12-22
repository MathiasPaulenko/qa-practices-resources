# Synthetic Test Data Generation — Companion

The runnable script from the [Synthetic Test Data Generation](https://qapractices.com/documentation/synthetic-test-data-generation/) guide on QAPractices.com.

## Files

| File | What it does |
| --- | --- |
| `generate_users.py` | Generates 1,000 seeded user records (id, email, country, created_at) with Faker 25 and writes them to `users.csv`. |

## Requirements

```bash
pip install faker==25.0.0 pandas==2.2.0
```

## Usage

```bash
python generate_users.py   # writes users.csv — identical output on every run
```

- `Faker.seed(12345)` makes the dataset deterministic: same script, same CSV, every machine. Change the seed when you intentionally want a different fixture, and record it in the test that consumes the file.
- For other locales pass the locale to the constructor, e.g. `Faker('pt_BR')`.

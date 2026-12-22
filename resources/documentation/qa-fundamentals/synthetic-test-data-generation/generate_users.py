"""Seeded user-record generator — companion to
https://qapractices.com/documentation/synthetic-test-data-generation/

Requires: faker==25.0.0, pandas==2.2.0  (pip install faker==25.0.0 pandas==2.2.0)

The seed is the point: Faker.seed(12345) makes the dataset identical on
every run, so a failing test can diff yesterday's data against today's and
know the data didn't change.
"""

from faker import Faker
import pandas as pd

fake = Faker()
Faker.seed(12345)

users = [{
    "id": i,
    "email": fake.email(),
    "country": fake.country_code(),
    "created_at": fake.date_time_between(start_date="-2y")
} for i in range(1000)]

pd.DataFrame(users).to_csv("users.csv", index=False)

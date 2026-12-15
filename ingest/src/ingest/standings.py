import os

import httpx
import psycopg
from psycopg.types.json import Jsonb

BASE_URL = "https://api-web.nhle.com"
ENDPOINT = "/v1/standings/now"


def fetch(endpoint: str) -> httpx.Response:
    response = httpx.get(BASE_URL + endpoint, timeout=10, follow_redirects=True)
    response.raise_for_status()
    return response


def save(endpoint: str, response: httpx.Response) -> int:
    with psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    ) as conn:
        row = conn.execute(
            """
            INSERT INTO raw.api_responses (endpoint, url, http_status, payload)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (endpoint, str(response.url), response.status_code, Jsonb(response.json())),
        ).fetchone()
    assert row is not None  # RETURNING always yields one row
    return int(row[0])


if __name__ == "__main__":
    resp = fetch(ENDPOINT)
    new_id = save(ENDPOINT, resp)
    print(f"Uložené: id={new_id}, {len(resp.content)} B")

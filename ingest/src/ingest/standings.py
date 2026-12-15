import httpx

from ingest.raw import save

BASE_URL = "https://api-web.nhle.com"
ENDPOINT = "/v1/standings/now"


def fetch(endpoint: str) -> httpx.Response:
    response = httpx.get(BASE_URL + endpoint, timeout=10, follow_redirects=True)
    response.raise_for_status()
    return response


if __name__ == "__main__":
    resp = fetch(ENDPOINT)
    new_id = save(ENDPOINT, resp)
    print(f"Uložené: id={new_id}, {len(resp.content)} B")

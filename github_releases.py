import json
import os
from urllib.request import Request, urlopen


API = "https://api.github.com"
OWNER = "2twofactorauth3-star"


def pages(path, agent):
    seen = set()
    for number in range(1, 101):
        url = f"{API}/{path}?per_page=100&page={number}"
        request = Request(url, headers={"User-Agent": agent, "Accept": "application/vnd.github+json"})
        if token := os.getenv("GH_TOKEN"):
            request.add_header("Authorization", f"Bearer {token}")
        with urlopen(request, timeout=20) as response:
            data = json.load(response)
        if not isinstance(data, list):
            raise ValueError("Invalid GitHub response")
        for item in data:
            if not isinstance(item, dict) or type(item.get("id")) is not int or item["id"] in seen:
                raise ValueError("Missing or repeated GitHub ID")
            seen.add(item["id"])
            yield item
        if len(data) < 100:
            return
    raise ValueError("Incomplete GitHub pagination")

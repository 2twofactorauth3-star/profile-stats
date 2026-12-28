from pathlib import Path
from urllib.request import Request, urlopen
import json
import sys
import time

from concurrent.futures import ThreadPoolExecutor
from growth import build, names
from sections import RAW, refresh
from stats import collect
from stats.activity import activity
from languages import FILES


AGENT = "He3HaukaX-Profile/1.0 (https://github.com/2twofactorauth3-star/profile-stats)"
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PROFILE = ROOT / "profile"
RESULT = ROOT / "snapshot.json"


def update_text(data, revision, write=False):
    updates = {}
    for filename, lang in FILES.items():
        path = PROFILE / filename
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular {filename}")
        old = path.read_text(encoding="utf-8")
        new = refresh(old, data, revision, lang)
        if old != new:
            updates[path] = new
    if write:
        for path, body in updates.items():
            path.write_text(body, encoding="utf-8")
    print("README changes", len(updates))


def prepare():
    data = collect(AGENT, force=True)
    print("Download counts", data["downloads"])
    print("Reviews", data["reviews"], "ratings", data["ratings"], "resources", data["resources"])
    if data["stale"]:
        print("::warning::Using fallback values for " + ", ".join(data["stale"]))
    if not data["reviews_complete"]:
        print("::warning::Review count is incomplete")
    if len(data["stale"]) == 4:
        raise RuntimeError("All four sources are unavailable")
    activity(data, AGENT)
    print("Resource pages and views", data["viewed"], data["view_count"])
    print("Telegram", data["telegram"])
    print("Releases", data["activity"])
    for key, report in data["recap"].items():
        print("Recap", key, sum(report["releases"]), sum(report["posts"]), sum(report["contributions"]))
    update_text(data, "0" * 40)
    build(DATA, data)
    RESULT.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def verify_chart(revision, name):
    url = f"{RAW}/{revision}/data/{name}"
    expected = (DATA / name).read_bytes()
    for attempt in range(5):
        try:
            request = Request(url, headers={"User-Agent": AGENT})
            with urlopen(request, timeout=20) as response:
                if response.read() == expected:
                    return
        except OSError as error:
            print("Waiting for chart", name, type(error).__name__)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Could not verify {name} on GitHub")


def publish(revision):
    data = json.loads(RESULT.read_bytes())
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda name: verify_chart(revision, name), names(data)))
    update_text(data, revision, write=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        prepare()
    elif len(sys.argv) == 3 and sys.argv[1] == "publish":
        publish(sys.argv[2])
    else:
        raise SystemExit("Use prepare or publish <revision>")

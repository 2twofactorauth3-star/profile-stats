import json
import re
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from github_releases import OWNER, pages


MODRINTH = "https://api.modrinth.com/v2/"
DISPLAY = {
    "WorldGuard-fork-hplugin": "WorldGuardFork",
    "Expansion-bungee-folia": "Expansion-bungee",
    "ToolRiseVPN-Client": "ToolRiseVPN Client",
    "ToolRiseVPN-Extensions": "ToolRiseVPN Extensions",
    "hVoiceChat-addon": "voicechat-addon",
}


def get(path, agent):
    request = Request(MODRINTH + path, headers={"User-Agent": agent})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def timestamp(value):
    return int(datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp())


def modrinth(agent):
    projects = get("user/RKmjiaZf/projects", agent)
    if not isinstance(projects, list) or not projects:
        raise ValueError("Modrinth projects missing")
    names = {}
    total = 0
    versions = []
    for project in projects:
        count = project["downloads"]
        if project["id"] in names or type(count) is not int or count < 0:
            raise ValueError("Invalid Modrinth project")
        names[project["id"]] = DISPLAY.get(project["title"], project["title"])
        total += count
        versions.extend(project["versions"])
    releases = []
    for offset in range(0, len(versions), 50):
        query = urlencode({"ids": json.dumps(versions[offset:offset + 50])})
        for item in get("versions?" + query, agent):
            if item["status"] != "listed":
                continue
            name = names[item["project_id"]]
            url = f'https://modrinth.com/plugin/{item["project_id"]}/version/{item["id"]}'
            releases.append(dict(name=name, version=item["version_number"], url=url,
                                 stamp=timestamp(item["date_published"]), source="Modrinth"))
    if not releases:
        raise ValueError("Missing Modrinth versions")
    return dict(downloads=total, releases=releases, projects=list(names.values()),
                follows=sum(p["followers"] for p in projects))


def github(agent):
    stars = 0
    projects, releases, counts = set(), [], {}
    for repo in pages(f"users/{OWNER}/repos", agent):
        stars += repo["stargazers_count"]
        name = repo["name"]
        if repo["private"] is not False or not re.fullmatch(r"[a-zA-Z0-9._-]+", name):
            raise ValueError("Unexpected repository")
        path = f"repos/{OWNER}/{name}/releases"
        label = DISPLAY.get(name, name)
        for release in pages(path, agent):
            if release["draft"]:
                continue
            assets = release["assets"]
            if not isinstance(assets, list):
                raise ValueError("Invalid assets list")
            if len(assets) >= 30:
                assets = pages(f"{path}/{release['id']}/assets", agent)
            for asset in assets:
                key = asset["id"]
                count = asset["download_count"]
                if type(key) is not int or key in counts or type(count) is not int or count < 0:
                    raise ValueError("Invalid GitHub release asset")
                counts[key] = count
            projects.add(label)
            releases.append(dict(name=label, version=release["tag_name"], url=release["html_url"],
                                 stamp=timestamp(release["published_at"]), source="GitHub"))
    if not counts:
        raise ValueError("No public release assets")
    return dict(downloads=sum(counts.values()), projects=sorted(projects), releases=releases, stars=stars)

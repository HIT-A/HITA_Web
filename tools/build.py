"""Build the public Android archive with Python 3.10+. Network is opt-in."""
import argparse
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import re
from string import Template
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "releases.json"
INDEX = ROOT / "docs/index.html"
REPO = "HIT-A/HITA_Android"
SOURCE = f"https://github.com/{REPO}/releases"
CST = timezone(timedelta(hours=8))
# Only these nonstandard tags were published as stable releases.
LEGACY = {"v3.2.0-release", "v3.0.3release", "v2.7.1-release", "v2.6.5-release",
          "v2.5.6-upstream.1", "v2.5.0new"}


def stable(tag):
    return tag in LEGACY or bool(re.fullmatch(r"v\d+\.\d+\.\d+", tag))


def urls(entry):
    tag, name = entry["tag"], entry["file"]
    return f"{SOURCE}/tag/{tag}", f"{SOURCE}/download/{tag}/{name}"


def validate(entries):
    if not entries:
        raise ValueError("Empty archive")
    seen = set()
    for entry in entries:
        tag = entry["tag"]
        if not stable(tag) or tag in seen:
            raise ValueError(f"Invalid or repeated tag {tag}")
        seen.add(tag)
        if not re.fullmatch(r"(?:HITA(?:[_-]?v?\d+\.\d+\.\d+(?:-release)?|_Android-\d+\.\d+\.\d+-release)?|app-release)\.apk", entry["file"]):
            raise ValueError(f"Review APK name for {tag}")
        if not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
            raise ValueError(f"Missing SHA-256 for {tag}")
        if type(entry["bytes"]) is not int or entry["bytes"] <= 0:
            raise ValueError(f"Invalid APK size for {tag}")
        datetime.strptime(entry["published"], "%Y-%m-%dT%H:%M:%SZ")
    if entries != sorted(entries, key=lambda row: row["published"], reverse=True):
        raise ValueError("Expected newest releases first")


def parse_releases(records):
    result = []
    for item in records:
        tag = item["tag_name"]
        if item["draft"] or item["prerelease"] or not stable(tag):
            continue
        apks = [a for a in item["assets"] if a["name"].lower().endswith(".apk")]
        if len(apks) != 1 or apks[0]["state"] != "uploaded":
            raise ValueError(f"Review APK assets for {tag}")
        apk = apks[0]
        digest = apk.get("digest") or ""
        if not digest.startswith("sha256:"):
            raise ValueError(f"No SHA-256 for {tag}")
        entry = dict(tag=tag, published=item["published_at"], file=apk["name"],
                     bytes=apk["size"], sha256=digest[7:])
        if urls(entry) != (item["html_url"], apk["browser_download_url"]):
            raise ValueError(f"Unexpected source URL for {tag}")
        result.append(entry)
    result.sort(key=lambda row: row["published"], reverse=True)
    validate(result)
    return result


def sync(existing):
    def api(endpoint, *flags):
        return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{endpoint}", *flags]))
    pages = api("releases?per_page=100", "--paginate", "--slurp")
    entries = parse_releases(item for page in pages for item in page)
    if entries[0]["tag"] != api("releases/latest")["tag_name"]:
        raise ValueError("Newest stable APK differs from GitHub latest. Review before publishing.")
    by_tag = {row["tag"]: row for row in entries}
    for row in existing:
        if by_tag.get(row["tag"]) != row:
            raise ValueError("Previously published asset changed or disappeared: " + row["tag"])
    return entries


def local_path(row):
    return f'apk/{row["tag"]}/{row["file"]}'


def present(row, hosted):
    tag = row["tag"]
    release, apk = urls(row)
    date = datetime.fromisoformat(row["published"].replace("Z", "+00:00")).astimezone(CST)
    version = re.match(r"v\d+\.\d+\.\d+", tag)[0]
    direct = tag in hosted
    return dict(tag=tag, version=version,
                link=local_path(row) if direct else apk,
                attr=f'download="HITA_{version}.apk"' if direct else 'rel="external"',
                source="本站直下 ·" if direct else "下载来源 ·",
                backup="GitHub 备用下载" if direct else "GitHub Releases",
                action="下载" if direct else "GitHub",
                series=tag[1:].split(".")[0], file=row["file"], sha=row["sha256"],
                date=date.strftime("%Y-%m-%d"), size=f'{row["bytes"] / (1024**2):.1f}',
                release=release, apk=apk)


def render(entries, hosted=frozenset()):
    validate(entries)
    template = Template((ROOT / "tools/page.html").read_text(encoding="utf-8"))
    row = Template((ROOT / "tools/row.html").read_text(encoding="utf-8"))
    versions = [present(entry, hosted) for entry in entries]
    series = sorted({item["series"] for item in versions}, key=int, reverse=True)
    options = "".join(f'<option value="{s}">{s}.x 系列</option>' for s in series)
    rows = "".join(row.substitute(**item, badge='<span class="badge">最新</span>' if i == 0 else "")
                   for i, item in enumerate(versions))
    return template.substitute(**versions[0], count=len(entries), options=options, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sync", action="store_true", help="Read public releases via gh and rebuild")
    mode.add_argument("--check", action="store_true", help="Fail if the generated site is stale")
    args = parser.parse_args()
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.sync:
        entries = sync(entries)
    html = render(entries)
    if args.check:
        if INDEX.read_text(encoding="utf-8") != html:
            raise SystemExit("Run python tools/build.py")
    else:
        if args.sync:
            MANIFEST.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8", newline="\n")
        INDEX.write_text(html, encoding="utf-8", newline="\n")
    print(f'{len(entries)} stable APKs, latest {entries[0]["tag"]}')


if __name__ == "__main__":
    main()

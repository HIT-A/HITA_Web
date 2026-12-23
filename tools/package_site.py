"""Stage the site and verified APKs in a new directory. Never commit binaries."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import time
from urllib.request import urlopen
from urllib.error import HTTPError

from build import MANIFEST, ROOT, local_path, render, urls, validate

# Leave space below the 1 GB Pages limit for HTML, images and packaging.
APK_BUDGET = 980_000_000
STATIC = ("style.css", "archive.js", "campus.svg", "hita.png", "icon-license.txt")


def select(entries, budget=APK_BUDGET):
    selected = []
    for entry in entries:
        if entry["bytes"] > budget:
            break
        selected.append(entry)
        budget -= entry["bytes"]
    if not selected:
        raise ValueError("Current APK exceeds the site budget")
    return selected


def copy_verified(input_file, output, entry):
    digest = hashlib.sha256()
    count = 0
    for block in iter(lambda: input_file.read(1024 * 512), b""):
        count += len(block)
        if count > entry["bytes"]:
            raise ValueError(f'Oversize asset: {entry["tag"]}')
        digest.update(block)
        output.write(block)
    if count != entry["bytes"] or digest.hexdigest() != entry["sha256"]:
        raise ValueError(f'Size or SHA-256 mismatch: {entry["tag"]}')


def stage(root, entry):
    dest = root / local_path(entry)
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = urls(entry)[1]
    for attempt in range(3):
        try:
            with urlopen(url, timeout=55) as response, dest.open("wb") as output:
                if response.status != 200 or not response.url.startswith("https://"):
                    raise ValueError(f'Unexpected response: {entry["tag"]}')
                copy_verified(response, output, entry)
            print("Verified", entry["tag"], entry["bytes"], flush=True)
            return
        except OSError as error:
            if attempt == 2 or (isinstance(error, HTTPError) and error.code == 404):
                raise
            time.sleep(2 ** attempt)


def main():
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    validate(entries)
    selected = select(entries)
    root = ROOT / "_site"
    root.mkdir()  # Never reuse an old or partially built directory.
    for name in STATIC:
        shutil.copyfile(ROOT / "docs" / name, root / name)
    with ThreadPoolExecutor(max_workers=3) as workers:
        list(workers.map(lambda entry: stage(root, entry), selected))
    index = render(entries, {row["tag"] for row in selected})
    (root / "index.html").write_text(index, encoding="utf-8", newline="\n")
    total = sum(path.stat().st_size for path in root.rglob("*") if path.is_file())
    if total >= 1_000_000_000:
        raise ValueError("Website exceeds the Pages size limit")
    print(f"Site ready: {len(selected)}/{len(entries)} APKs, {total} bytes")


if __name__ == "__main__":
    main()

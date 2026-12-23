import hashlib
import json
from io import BytesIO
import unittest
import build
import package_site


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads(build.MANIFEST.read_text(encoding="utf-8"))

    def test_archive(self):
        build.validate(self.rows)
        self.assertEqual(len(self.rows), len({build.local_path(r) for r in self.rows}))
        for item in self.rows:
            self.assertTrue(build.urls(item)[1].startswith(build.SOURCE + "/download/"))

    def test_release_policy(self):
        row = self.rows[0]
        release, apk = build.urls(row)
        item = dict(tag_name=row["tag"], published_at=row["published"],
                    html_url=release, draft=False, prerelease=False, assets=[
                        dict(name=row["file"], state="uploaded", size=row["bytes"],
                             browser_download_url=apk, digest="sha256:" + row["sha256"])
                    ])
        self.assertEqual([row], build.parse_releases([
            item, dict(item, draft=True), dict(item, prerelease=True),
            dict(item, tag_name="v4.0.0-beta.1"), dict(item, tag_name="v4.0.0-rc.2")
        ]))
        for change in (dict(assets=[]), dict(assets=item["assets"] * 2),
                       dict(html_url="https://example.com/")):
            with self.assertRaises(ValueError):
                build.parse_releases([dict(item, **change)])

    def test_malformed_manifest(self):
        for fields in (dict(file="diag.apk"), dict(file="../HITA.apk"),
                       dict(sha256="bad"), dict(tag="v1.2.3-test"), dict(bytes=-1)):
            with self.assertRaises(ValueError):
                build.validate([dict(self.rows[0], **fields)])
        with self.assertRaises(ValueError):
            build.validate([self.rows[0]] * 2)

    def test_integrity(self):
        data = b"synthetic APK fixture"
        entry = dict(tag="v1.2.3", bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        output = BytesIO()
        package_site.copy_verified(BytesIO(data), output, entry)
        self.assertEqual(data, output.getvalue())
        for bad in (data[:-1], data + b"x", b"X" + data[1:]):
            with self.assertRaises(ValueError):
                package_site.copy_verified(BytesIO(bad), BytesIO(), entry)

    def test_capacity_and_fallback(self):
        latest, other = self.rows[:2]
        with self.assertRaises(ValueError):
            package_site.select(self.rows, latest["bytes"] - 1)
        self.assertEqual(package_site.select(self.rows, latest["bytes"]), [latest])
        rendered = build.render(self.rows, {latest["tag"]})
        self.assertIn(build.local_path(latest), rendered)
        self.assertNotIn(build.local_path(other), rendered)
        self.assertIn(build.urls(other)[1], rendered)
        self.assertIn(build.urls(latest)[1], rendered)

    def test_static_downloads(self):
        hosted = package_site.select(self.rows)
        html = build.render(self.rows, {row["tag"] for row in hosted})
        self.assertEqual(len(self.rows), html.count("<li data-tag="))
        for row in hosted:
            self.assertIn('href="' + build.local_path(row) + '"', html)
            self.assertIn(row["sha256"], html)
        self.assertNotIn('href="apk/', build.render(self.rows))
        self.assertIn("2026-12-22", build.present(dict(self.rows[0], published="2026-12-21T18:26:21Z"), set())["date"])

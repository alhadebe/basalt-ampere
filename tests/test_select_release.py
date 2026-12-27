import unittest

from scripts.select_release import select

TAG = "v0.11.0-ampere.4"
NAME = f"basalt-{TAG}-linux-x64.tar.gz"
DIGEST = "a" * 64
URL = f"https://github.com/dunkman/Basalt-Ampere/releases/download/{TAG}/{NAME}"


def release():
    return {
        "tag_name": TAG, "draft": False, "prerelease": False,
        "assets": [
            {"name": f"basalt-{TAG}-linux-x64-sm80.tar.gz"},
            {"name": f"basalt-{TAG}-windows-x64.zip"},
            {"name": NAME, "state": "uploaded", "size": 123,
             "digest": f"sha256:{DIGEST}", "browser_download_url": URL},
        ],
    }


class SelectReleaseTest(unittest.TestCase):
    def test_exact_sm86_asset(self):
        self.assertEqual(select(release()), {"tag": TAG, "url": URL, "sha256": DIGEST})

    def test_prerelease_and_draft(self):
        for key in ("prerelease", "draft"):
            with self.subTest(key=key):
                data = release()
                data[key] = True
                with self.assertRaises(ValueError):
                    select(data)

    def test_missing_or_duplicate_asset(self):
        for assets in ([], [release()["assets"][-1]] * 2):
            with self.subTest(assets=assets):
                data = release()
                data["assets"] = assets
                with self.assertRaises(ValueError):
                    select(data)

    def test_bad_asset_metadata(self):
        for key, value in (("digest", None), ("digest", "sha256:nope"),
                           ("state", "new"), ("size", 0), ("browser_download_url", "https://example.com/a")):
            with self.subTest(key=key, value=value):
                data = release()
                data["assets"][-1][key] = value
                with self.assertRaises(ValueError):
                    select(data)

    def test_bad_tag(self):
        for tag in ("latest", "v0.11.0/../x", "v0.11.0\nsha256=fake", "v1.0.0-ampere.4;bad"):
            with self.subTest(tag=tag):
                data = release()
                data["tag_name"] = tag
                with self.assertRaises(ValueError):
                    select(data)


if __name__ == "__main__":
    unittest.main()

import contextlib
from copy import deepcopy
from email.message import Message
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import build_markdown
import download_images
import export_dynamics as exporter


MEMBER = "123456"
PROFILE = f"https://m.cichang.net/community/{exporter.COMMUNITY}/profile/abc"
PHOTO = "https://public.qn.cichang.net/photo.png"
MISSING = "https://public.qn.cichang.net/missing.jpg"
PNG = b"\x89PNG\r\n\x1a\n" + b"example fixture" * 5


def item(number, body=(), assets=(), repost=None):
    return {
        "id": f"{number:024x}", "url": f"https://m.cichang.net/moments/{number:024x}",
        "author": "测试会员", "date": "2026-12-04 09:05", "body": list(body),
        "assets": list(assets), "links": [], "stats": ["转发", "2", "7"], "repost": repost,
    }


def image(url):
    return {"kind": "image", "src": url, "poster": ""}


def page(number, total, items, *, count=609, empty=False):
    return {
        "version": 1, "page": number, "totalPages": total, "last": number == total,
        "profileUrl": PROFILE, "memberId": MEMBER, "memberName": "测试会员",
        "profileCount": count, "empty": empty, "items": items,
    }


class ExportTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.checkpoints = self.reload()

    def reload(self):
        return exporter.Checkpoints(self.root / "state", MEMBER, exporter.COMMUNITY)

    def render(self, *, images=False):
        output = self.root / "出口 含空格.md"
        result = exporter.render(self.checkpoints, output, no_images=not images, overwrite=False)
        return result, output.read_text()

    def test_single_page_preserves_body_and_zero_image_export(self):
        self.checkpoints.add(page(1, 1, [item(1, ["正文包含首页。", "", "2026"])], count=1))
        result, note = self.render()
        self.assertTrue(result["complete"])
        self.assertIn("正文包含首页。  \n  \n2026", note)
        self.assertIn("评论 2", note)
        self.assertIn(f"/moments/{1:024x}", note)
        self.assertFalse(list(self.root.glob("*_assets")))

    def test_empty_requires_explicit_empty_state(self):
        with self.assertRaises(exporter.Incomplete):
            self.checkpoints.add(page(1, 1, [], count=0))
        self.checkpoints.add(page(1, 1, [], count=0, empty=True))
        self.assertEqual(self.render()[0]["uniquePosts"], 0)

    def test_identity_gap_repeat_and_resume(self):
        first = page(1, 3, [item(1), item(2)])
        wrong_member = dict(first, memberId="000000")
        with self.assertRaisesRegex(ValueError, "会员 ID"):
            self.checkpoints.add(wrong_member)
        self.checkpoints.add(first)
        self.checkpoints = self.reload()
        self.checkpoints.add(deepcopy(first))
        with self.assertRaisesRegex(ValueError, "不连续"):
            self.checkpoints.add(page(3, 3, [item(4)]))
        with self.assertRaisesRegex(ValueError, "新的卡片"):
            self.checkpoints.add(page(2, 3, [item(1), item(2)]))
        with self.assertRaisesRegex(ValueError, "未确认"):
            self.render()
        self.checkpoints.add(page(2, 3, [item(2), item(3)]))
        self.checkpoints.add(page(3, 3, [item(4)]))
        result, note = self.render()
        self.assertEqual(result["uniquePosts"], 4)
        self.assertEqual(note.count("[原动态]"), 4)

    def test_wait_for_cards_after_pager_changes(self):
        first = page(1, 2, [item(1)])
        stalled = page(2, 2, [item(1)])
        second = page(2, 2, [item(2)])
        responses = iter([first, first, first, stalled, stalled, second])
        actions = []
        def agent(_session, action, *_args):
            actions.append(action)
            return {"result": next(responses)} if action == "eval" else {}
        with patch.object(exporter, "agent_command", side_effect=agent), patch.object(exporter.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            exporter.collect(self.checkpoints, "test", 30)
        self.assertEqual(actions.count("click"), 1)
        self.assertTrue(self.reload().complete)

    def test_profile_count_mismatch_keeps_610_unique_ids(self):
        prefix = "同一开头" * 70
        self.checkpoints.add(page(1, 2, [item(n, [prefix + str(n)]) for n in range(1, 301)]))
        self.checkpoints.add(page(2, 2, [item(n, [prefix + str(n)]) for n in range(301, 611)]))
        result, note = self.render()
        self.assertEqual(result["uniquePosts"], 610)
        self.assertIn("主页显示 609 条", note)
        self.assertIn("实际导出 **610 条**", note)

    def test_attachment_ownership_repost_and_partial_media_failure(self):
        text = item(1, ["只有文字"])
        pictures = item(2, [], [image(PHOTO), image(MISSING)])
        quoted = item(4, ["原作者正文"], [image(PHOTO)])
        repost = item(3, ["转发说明"], repost=quoted)
        self.checkpoints.add(page(1, 1, [text, pictures, repost], count=3))

        def fetch(url, target, **_options):
            if url == MISSING:
                raise HTTPError(url, 403, "Forbidden", None, None)
            result = target.with_suffix(".png")
            result.write_bytes(PNG)
            return result

        with patch.object(exporter, "fetch_image", side_effect=fetch):
            result, note = self.render(images=True)
        sections = note.split("\n## ")[1:]
        self.assertNotIn("![", sections[0])
        self.assertIn("下载失败", sections[1])
        self.assertIn("![配图]", sections[1])
        self.assertIn("> ![配图]", sections[2])
        self.assertIn("> **转发的原动态", sections[2])
        self.assertEqual(result["imageFailures"], 1)
        self.assertEqual(result["imagesDownloaded"], 1)
        self.assertEqual(len(list(self.root.glob("*_assets/*.png"))), 1)
        relative = sections[1].split("![配图](<", 1)[1].split(">)", 1)[0]
        self.assertTrue((self.root / relative.replace("%20", " ")).is_file())

    def test_legacy_text_encodings_and_page_end(self):
        first = self.root / "page_001.txt"
        first.write_text("2026-01-01 12:00\n包括首页这段\n2026-01-01 11:00\n本页最后一条\n", encoding="utf-8")
        second = self.root / "page_002.txt"
        second.write_text("2026-01-01 10:00\n旧归档\n", encoding="utf-16")
        records = build_markdown.parse_pages(self.root)
        self.assertEqual([p["content"][0] for p in records], ["包括首页这段", "本页最后一条", "旧归档"])
        assets = self.root / "images"
        assets.mkdir()
        (assets / "p001_00.png").write_bytes(PNG)
        note = self.root / "legacy.md"
        with contextlib.redirect_stdout(io.StringIO()):
            build_markdown.generate_markdown(records, "测试", MEMBER, note, {"001": [{"url": PHOTO}]}, assets)
        history = note.read_text()
        self.assertNotIn("![", history.split("## 历史归档配图")[0])
        self.assertIn("![历史配图](<images/p001_00.png>)", history)

    def test_refuses_html_image_response(self):
        class Response(io.BytesIO):
            headers = Message()
            headers.add_header("Content-Type", "text/html")

        with patch.object(download_images.urllib.request, "build_opener") as opener:
            opener.return_value.open.return_value = Response(b"<html>error</html>")
            with self.assertRaisesRegex(ValueError, "不是受支持的图片"):
                download_images.fetch_image(PHOTO, self.root / "photo.png")
        self.assertFalse(list(self.root.iterdir()))

    def test_ingest_render_command_line(self):
        incoming = self.root / "incoming.json"
        incoming.write_text(json.dumps(page(1, 1, [item(1, ["离线样例"])], count=1)))
        script = [sys.executable, str(SCRIPTS / "export_dynamics.py"), "--state-dir", str(self.root / "state"),
                  "--member-id", MEMBER]
        subprocess.run([*script, "ingest", str(incoming)], capture_output=True, check=True)
        result = subprocess.run([*script, "render", "--output", str(self.root / "actual.md"), "--no-images"],
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout)["uniquePosts"], 1)
        self.assertIn("离线样例", (self.root / "actual.md").read_text())


if __name__ == "__main__":
    unittest.main()

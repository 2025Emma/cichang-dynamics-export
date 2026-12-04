"""Checkpoint and render a verified export of Cichang profile dynamics."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
from http.client import IncompleteRead
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from download_images import IMAGE_HOSTS, fetch_image, image_extension

CAPTURE = Path(__file__).with_name("capture_page.js")
COMMUNITY = "595312894dd6a31af80a80d5"
PROFILE_PATH = re.compile(r"/community/([0-9a-f]{24})/profile/[A-Za-z0-9_-]+/?")
POST_ID = re.compile(r"[0-9a-f]{24}")
POST_DATE = re.compile(r"\d{4}-\d{2}-\d{2} \d{1,2}:\d{2}")
PAGER = "span.m-x-20.f18"


class Incomplete(ValueError):
    """The browser has yet to render a consistent page."""


def profile_path(value):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or parsed.netloc != "m.cichang.net":
        return None
    return PROFILE_PATH.fullmatch(parsed.path)


def validate_post(post, *, nested=False):
    required_lists = ("body", "links", "assets", "stats")
    if not isinstance(post, dict) or not POST_ID.fullmatch(post.get("id", "")):
        raise ValueError("发现无效的动态 ID")
    if any(not isinstance(post.get(field), list) for field in required_lists):
        raise ValueError(f"动态 {post['id']} 的结构无效")
    if not nested and (not post.get("author") or not POST_DATE.fullmatch(post.get("date", ""))):
        raise Incomplete(f"动态 {post['id']} 的作者或时间尚未就绪")
    if post.get("repost") is not None:
        validate_post(post["repost"], nested=True)


def validate_page(page, member_id, community):
    if not isinstance(page, dict) or page.get("version") != 1:
        raise ValueError("不支持的页面记录")
    match = profile_path(page.get("profileUrl", ""))
    if not match or match[1] != community:
        raise ValueError("浏览器不在目标社区的个人主页")
    observed_member = page.get("memberId")
    if observed_member and observed_member != member_id:
        raise ValueError(f"会员 ID 不符，页面显示 {observed_member}，预期 {member_id}")
    if not observed_member or not page.get("memberName"):
        raise Incomplete("会员身份尚未就绪")
    number, total = page.get("page"), page.get("totalPages")
    if type(number) is not int or type(total) is not int or not 1 <= number <= total:
        raise Incomplete("分页信息尚未就绪")
    if page.get("last") is not (number == total):
        raise Incomplete("页码与下一页按钮状态不一致")
    items = page.get("items")
    if not isinstance(items, list) or not items and not (
        page.get("empty") and page.get("profileCount") == 0 and number == total == 1
    ):
        raise Incomplete("动态卡片尚未就绪")
    for item in items:
        validate_post(item)
    ids = [item["id"] for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("单页中存在重复的动态 ID")
    return ids


def atomic_text(path, text):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        file.write(text)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class Checkpoints:
    def __init__(self, directory, member_id, community):
        self.directory = directory
        self.member_id = member_id
        self.community = community
        self.pages = []
        self.ids = set()
        for path in sorted(directory.glob("page_*.json")):
            page = json.loads(path.read_text(encoding="utf-8"))
            if path.name != f"page_{page['page']:06d}.json":
                raise ValueError(f"断点文件名与页码不一致（{path.name}）")
            self.add(page, write=False)

    def add(self, page, *, write=True):
        ids = validate_page(page, self.member_id, self.community)
        number = page["page"]
        if self.pages:
            first = self.pages[0]
            if (profile_path(page["profileUrl"])[0].rstrip("/") != profile_path(first["profileUrl"])[0].rstrip("/")
                    or page["totalPages"] != first["totalPages"]):
                raise ValueError("个人主页或总页数变化，重新采集前保留现有断点")
        if number <= len(self.pages):
            old_ids = [item["id"] for item in self.pages[number - 1]["items"]]
            if ids != old_ids:
                raise ValueError(f"已保存的第 {number} 页发生变化，现有断点未覆盖")
            return
        if number != len(self.pages) + 1 or self.complete:
            raise ValueError(f"页码不连续，收到第 {number} 页")
        if ids and set(ids).issubset(self.ids):
            raise Incomplete(f"第 {number} 页没有新的卡片 ID，等待页面装载")
        if write:
            self.directory.mkdir(parents=True, exist_ok=True)
            path = self.directory / f"page_{number:06d}.json"
            atomic_text(path, json.dumps(page, ensure_ascii=False) + "\n")
        self.pages.append(page)
        self.ids.update(ids)

    @property
    def complete(self):
        return bool(self.pages and self.pages[-1]["last"])

    def status(self):
        return {
            "savedPages": len(self.pages),
            "totalPages": self.pages[-1]["totalPages"] if self.pages else None,
            "uniquePosts": len(self.ids),
            "complete": self.complete,
        }


def safe_url(value):
    try:
        parsed = urlsplit(value)
        if parsed.scheme in ("https", "http") and parsed.hostname and not parsed.username and not parsed.password:
            return value
    except ValueError:
        pass
    return ""


def image_key(value):
    parsed = urlsplit(value)
    if (parsed.hostname in IMAGE_HOSTS and "&" not in parsed.query
            and parsed.query.startswith(("imageView2/", "imageMogr2/", "thumbnail/"))):
        return parsed._replace(query="").geturl()
    return value


def images_in(post):
    for asset in post["assets"]:
        if asset["kind"] == "image" and safe_url(asset["src"]):
            yield asset["src"]
        if safe_url(asset["poster"]):
            yield asset["poster"]
    if post.get("repost"):
        yield from images_in(post["repost"])


def download_asset(entry, directory):
    key, shown = entry
    stem = hashlib.sha256(key.encode()).hexdigest()[:20]
    for existing in directory.glob(stem + ".*"):
        with existing.open("rb") as file:
            if image_extension(file.read(32)) == existing.suffix:
                return key, existing, ""
    error = ""
    for url in dict.fromkeys((key, shown)):
        for attempt in range(2):
            try:
                path = fetch_image(url, directory / stem, detect_extension=True, hosts=IMAGE_HOSTS)
                return key, path, ""
            except (OSError, IncompleteRead, ValueError) as exc:
                error = str(exc)
                if isinstance(exc, HTTPError):
                    exc.close()
                transient = isinstance(exc, (OSError, IncompleteRead)) and (
                    not isinstance(exc, HTTPError) or exc.code in (408, 429, 500, 502, 503, 504)
                )
                if not transient:
                    break
                if attempt == 0:
                    time.sleep(0.5)
    return key, None, error


def escape(text):
    return re.sub(r"([\\\x60*_[\]<>])", r"\\\1", text)


def body_line(value):
    text = escape(value.rstrip())
    text = re.sub(r"^([ \t]*)(#{1,6}|[-+])(?=\s)", r"\1\\\2", text)
    text = re.sub(r"^([ \t]*\d+)([.)])(?=\s)", r"\1\\\2", text)
    if re.fullmatch(r"\s*(?:-{3,}|={3,})", text):
        text = "\\" + text
    return text


def link(title, url):
    destination = url.replace("<", "%3C").replace(">", "%3E").replace(" ", "%20")
    return f"[{escape(title)}](<{destination}>)"


def post_lines(post, resources, output, no_images):
    lines = [body_line(text) for paragraph in post["body"] for text in paragraph.split("\n")]
    body = "  \n".join(lines).strip()
    result = [body, ""] if body else []
    seen_images, seen_links = set(), set()

    def append_image(src, label):
        if not safe_url(src):
            return
        key = image_key(src)
        if key in seen_images:
            return
        seen_images.add(key)
        path = resources.get(key)
        if path:
            result.extend(["!" + link(label, path.relative_to(output.parent).as_posix()), ""])
        else:
            desc = label if no_images else f"{label}（下载失败）"
            result.extend([link(desc, src), ""])

    for asset in post["assets"]:
        kind, src, poster = asset["kind"], asset["src"], asset["poster"]
        if kind == "image":
            append_image(src, "配图")
        else:
            append_image(poster, "媒体封面")
            if safe_url(src) and src not in seen_links:
                seen_links.add(src)
                result.extend([link("原视频" if kind == "video" else "原音频", src), ""])
    for item in post["links"]:
        url = safe_url(item["url"])
        if url and url not in seen_links:
            seen_links.add(url)
            result.extend([link(item["title"] or url, url)])
            if item["summary"] and item["summary"] != item["title"]:
                result.append(escape(item["summary"]))
            result.append("")
    repost = post.get("repost")
    if repost:
        title = " · ".join(filter(None, ("转发的原动态", repost["author"], repost["date"])))
        quoted = [f"**{escape(title)}**", "", *post_lines(repost, resources, output, no_images)]
        if safe_url(repost["url"]):
            quoted.append(link("转发来源", repost["url"]))
        result.extend(["> " + line if line else ">" for text in quoted for line in text.split("\n")])
        result.append("")
    return result


def render(checkpoints, output, *, no_images, overwrite):
    if not checkpoints.complete:
        raise ValueError("尚未确认采集到末页，已保存的断点可以继续使用")
    if output.exists() and not overwrite:
        raise ValueError(f"输出已存在（{output}），可指定新路径")
    output.parent.mkdir(parents=True, exist_ok=True)
    first, last = checkpoints.pages[0], checkpoints.pages[-1]
    posts = {}
    for page in checkpoints.pages:
        for item in page["items"]:
            posts.setdefault(item["id"], item)
    posts = sorted(posts.values(), key=lambda post: (post["date"][:11], post["date"][11:].zfill(5)), reverse=True)
    sources = {}
    for post in posts:
        for source in images_in(post):
            sources.setdefault(image_key(source), source)
    resources, failures = {}, {}
    if sources and not no_images:
        directory = output.with_name(output.stem + "_assets")
        directory.mkdir(exist_ok=True)
        with ThreadPoolExecutor(max_workers=8) as executor:
            for key, file, error in executor.map(lambda entry: download_asset(entry, directory), sources.items()):
                if file:
                    resources[key] = file
                else:
                    failures[key] = error
    count = last.get("profileCount")
    shown = "未读取" if count is None else f"{count} 条"
    reprints = sum(bool(post.get("repost")) for post in posts)
    lines = [
        f"# {escape(first['memberName'])} · 社区动态", "",
        f"会员 ID `{first['memberId']}` · 主页显示 {shown} · 实际导出 **{len(posts)} 条**（{len(checkpoints.pages)} 页）",
    ]
    if count is not None and count != len(posts):
        lines.append(f"主页计数与列表相差 {abs(count - len(posts))} 条。列表中有 {reprints} 条带原文的转发，已计入导出总数。")
    if posts:
        lines.append(f"时间范围 {posts[-1]['date']} 至 {posts[0]['date']}。")
    if no_images:
        lines.append(f"{len(sources)} 张配图和封面保留在线链接。")
    else:
        lines.append(f"已保存 {len(resources)} 张配图和封面，{len(failures)} 张下载失败。")
    lines.extend(["", link("会员主页", first["profileUrl"]), ""])
    for number, post in enumerate(posts, 1):
        lines.extend(["---", "", f"## {number}. {post['date']}", "", *post_lines(post, resources, output, no_images)])
        stats = [
            f"{label} {value if value.isdecimal() else 0}"
            for label, value in zip(("转发", "评论", "点赞"), post["stats"])
        ]
        source = "https://m.cichang.net/moments/" + post["id"]
        lines.extend([" · ".join([*stats, link("原动态", source)]), ""])
    atomic_text(output, "\n".join(lines).rstrip() + "\n")
    return {
        "output": str(output), **checkpoints.status(), "profileCount": count,
        "imagesDownloaded": len(resources), "imagesLinked": len(sources) - len(resources),
        "imageFailures": len(failures),
    }


def agent_command(session, *args):
    result = subprocess.run(
        ["agent-browser", "--session", session, "--json", *args],
        capture_output=True, text=True, encoding="utf-8", timeout=20,
    )
    if result.returncode:
        raise ValueError("agent-browser 调用失败，请检查已登录的会话及当前标签页")
    answer = json.loads(result.stdout)
    if not answer.get("success"):
        raise ValueError(answer.get("error") or "agent-browser 调用失败")
    return answer["data"]


def collect(checkpoints, session, timeout):
    javascript = "(" + CAPTURE.read_text(encoding="utf-8") + ")()"
    while not checkpoints.complete:
        expected = len(checkpoints.pages) + 1
        deadline = time.monotonic() + timeout
        last_reason = "等待分页"
        while True:
            page = agent_command(session, "eval", javascript)["result"]
            try:
                validate_page(page, checkpoints.member_id, checkpoints.community)
                if page["page"] > expected:
                    raise ValueError(f"当前第 {page['page']} 页，缺少第 {expected} 页")
                if page["page"] == expected:
                    checkpoints.add(page)
                    break
                if page["last"]:
                    raise ValueError("网页提前到达末页，请核对断点")
                checkpoints.add(page)
                agent_command(session, "click", PAGER + " + button")
                # Wait for a transition before considering another click on this page.
                previous = page["page"]
                while time.monotonic() < deadline:
                    page = agent_command(session, "eval", javascript)["result"]
                    if page.get("page") and page["page"] != previous:
                        break
                    time.sleep(0.5)
                last_reason = f"第 {previous} 页翻页超时"
                if page.get("page") == previous or time.monotonic() >= deadline:
                    raise ValueError(last_reason)
            except Incomplete as exc:
                last_reason = str(exc)
            if time.monotonic() >= deadline:
                raise ValueError(last_reason)
            time.sleep(0.4)
        print(json.dumps(checkpoints.status(), ensure_ascii=False), flush=True)


def serve(checkpoints):
    route = "/" + secrets.token_urlsafe(24)
    capture_source = html.escape(CAPTURE.read_text(encoding="utf-8"))

    class Handler(BaseHTTPRequestHandler):
        def send_status(self, status, error=""):
            page = (
                '<meta charset="utf-8"><title>Cichang local export</title>'
                '<label>Capture script<textarea id="capture" readonly>' + capture_source + '</textarea></label>'
                '<form method="post"><label>Page data<textarea id="payload" name="payload" required></textarea></label>'
                '<button type="submit">Save local page</button></form>'
                '<p id="status">' + html.escape(json.dumps(checkpoints.status(), ensure_ascii=False)) + '</p>'
                '<p id="error">' + html.escape(error) + '</p>'
            ).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; form-action 'self'; frame-ancestors 'none'")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)

        def request_matches(self):
            return self.path == route and self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            if self.request_matches():
                self.send_status(200)
            else:
                self.send_error(404)

        def do_POST(self):
            origin = f"http://127.0.0.1:{self.server.server_port}"
            if not self.request_matches() or self.headers.get("Origin") != origin:
                self.send_error(403)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 8_000_000:
                    raise ValueError("页面数据大小无效")
                body = self.rfile.read(size).decode("utf-8")
                data = json.loads(parse_qs(body, strict_parsing=True)["payload"][0])
                checkpoints.add(data)
            except (AttributeError, KeyError, TypeError, ValueError) as exc:
                self.send_status(400, str(exc))
                return
            self.send_response(303)
            self.send_header("Location", route)
            self.end_headers()

        def log_message(self, _format, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}{route}", flush=True)
        server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", required=True, type=Path)
    parser.add_argument("--member-id", required=True)
    parser.add_argument("--community-id", default=COMMUNITY)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("status")
    actions.add_parser("serve")
    actions.add_parser("ingest").add_argument("page_file", type=Path)
    browser = actions.add_parser("collect")
    browser.add_argument("--session", required=True)
    browser.add_argument("--page-timeout", default=35, type=float)
    final = actions.add_parser("render")
    final.add_argument("--output", required=True, type=Path)
    final.add_argument("--no-images", action="store_true")
    final.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"\d+", args.member_id) or not re.fullmatch(r"[0-9a-f]{24}", args.community_id):
        parser.error("会员 ID 或社区 ID 格式错误")
    try:
        checkpoints = Checkpoints(args.state_dir, args.member_id, args.community_id)
        if args.action == "serve":
            serve(checkpoints)
            return
        if args.action == "ingest":
            checkpoints.add(json.loads(args.page_file.read_text(encoding="utf-8")))
        if args.action == "collect":
            collect(checkpoints, args.session, args.page_timeout)
        result = checkpoints.status()
        if args.action == "render":
            result = render(checkpoints, args.output, no_images=args.no_images, overwrite=args.overwrite)
        print(json.dumps(result, ensure_ascii=False))
    except KeyboardInterrupt:
        if args.action != "serve":
            raise
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""
Parse cichang.net community dynamics page text files + image JSONs and generate structured Markdown.
Usage:
  python build_markdown.py --input-dir <dir_with_page_txt> --output <output.md> --name <member_name> --member-id <id>
  python build_markdown.py ... --image-dir <dir_with_page_images_json> --image-output-dir <local_images_dir>
"""

import os
import re
import json
import argparse
from datetime import datetime


def parse_pages(input_dir):
    """Parse all page_*.txt files and extract individual posts."""
    posts = []
    seen_keys = set()

    files = sorted(
        (f for f in os.listdir(input_dir) if re.fullmatch(r'page_\d+\.txt', f)),
        key=lambda f: int(f[5:-4]),
    )

    def add_post(post):
        if post and post.get('content'):
            key = (post['date'], tuple(post['tags']), tuple(post['content']))
            if key not in seen_keys:
                seen_keys.add(key)
                posts.append(post)

    for fname in files:
        fpath = os.path.join(input_dir, fname)
        # Extract page number for associating images later
        page_match = re.search(r'(\d+)', fname)
        page_num = page_match.group(1) if page_match else None

        with open(fpath, 'rb') as f:
            raw = f.read()
        encoding = 'utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
        lines = raw.decode(encoding).splitlines()

        current_post = None
        post_index_on_page = 0  # Track which post we're on this page (for image mapping)

        for line in lines:
            line = line.rstrip('\n').rstrip('\r')
            if not line.strip():
                continue

            if line.strip() in {'返回', '首页', '登录', '注册', '扫码'}:
                continue

            # Date pattern: start of a new post
            if re.match(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$', line):
                add_post(current_post)

                current_post = {
                    'date': line,
                    'tags': [],
                    'content': [],
                    'interactions': [],
                    '_page': page_num,
                    '_post_idx': post_index_on_page
                }
                post_index_on_page += 1
                continue

            if not current_post:
                continue

            if line.startswith('#') and len(line) > 1 and len(line) < 50:
                if 'tags' not in current_post:
                    current_post['tags'] = []
                current_post['tags'].append(line)
                continue

            if re.match(r'^\d+$', line) and current_post:
                if 'interactions' not in current_post:
                    current_post['interactions'] = []
                current_post['interactions'].append(line)
                continue

            if 'content' not in current_post:
                current_post['content'] = []
            current_post['content'].append(line)

        add_post(current_post)

    return posts


def load_images(image_dir):
    """Load per-page image URL data from JSON files."""
    if not image_dir or not os.path.isdir(image_dir):
        return {}

    images_by_page = {}
    json_files = sorted([f for f in os.listdir(image_dir) if re.match(r'page_images_\d+\.json$', f)])

    for jf in json_files:
        page_match = re.search(r'(\d+)', jf)
        page_num = page_match.group(1) if page_match else None
        if not page_num:
            continue

        fpath = os.path.join(image_dir, jf)
        try:
            with open(fpath, 'r', encoding='utf-8-sig') as f:
                raw = f.read().strip()
            # Handle double-encoded JSON string
            try:
                data = json.loads(raw)
                if isinstance(data, str):
                    data = json.loads(data)
            except:
                # Try with utf-8 encoding
                with open(fpath, 'r', encoding='utf-8') as f2:
                    raw = f2.read().strip()
                data = json.loads(raw)
                if isinstance(data, str):
                    data = json.loads(data)
            imgs = data.get('pageImages', [])
            if imgs:
                images_by_page[page_num] = imgs
        except Exception as e:
            print(f"  Warning: Could not parse {jf}: {e}")

    print(f"Loaded images from {len(images_by_page)} pages")
    total_imgs = sum(len(v) for v in images_by_page.values())
    print(f"Total image URLs found: {total_imgs}")
    return images_by_page


def generate_markdown(posts, member_name, member_id, output_path, images_by_page=None, local_image_dir=None):
    """Generate final markdown file from parsed posts, with optional image embedding."""
    total = len(posts)

    header = f"""# {member_name} · 诺言社区全部动态

> 会员ID: **{member_id}** | 动态总数: **{total}** 条 | 导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 动态列表（按时间倒序）

"""

    parts = [header]

    for idx, post in enumerate(posts, 1):
        date_str = post.get('date', '未知时间')
        tags_str = ''
        if post.get('tags'):
            tags_str = ' ' + ' '.join(post['tags'])

        part = f"### [{idx}] {date_str}{tags_str}\n\n"

        # Content body
        if post.get('content'):
            for cl in post['content']:
                part += f"{cl}\n"

        part += "\n"

        # Interaction data
        if post.get('interactions') and len(post['interactions']) >= 1:
            nums = post['interactions']
            if len(nums) >= 3:
                part += f"📊 互动: {nums[0]} 转发 / {nums[1]} 评论 / {nums[2]} 赞\n"
            elif len(nums) == 2:
                part += f"📊 互动: {nums[0]} / {nums[1]}\n"
            elif len(nums) == 1:
                part += f"📊 互动: {nums[0]}\n"

        part += "---\n\n"
        parts.append(part)

    if images_by_page:
        parts.append("## 历史归档配图\n\n旧采集文件记录了每张图片所在的页面。\n\n")
        for page, images in sorted(images_by_page.items(), key=lambda pair: int(pair[0])):
            parts.append(f"### 第 {int(page)} 页\n\n")
            for index, image in enumerate(images):
                url = image.get('url', '')
                if not url:
                    continue
                target = url
                if local_image_dir:
                    filename = f"p{page}_{index:02d}.{_get_ext(url)}"
                    path = os.path.join(local_image_dir, filename)
                    if os.path.isfile(path):
                        target = os.path.relpath(path, os.path.dirname(output_path) or '.').replace(os.sep, '/')
                target = target.replace('<', '%3C').replace('>', '%3E')
                parts.append(f"![历史配图](<{target}>)\n\n")

    footer = f"---\n\n*由 cichang-dynamics-export skill 自动生成 · 共 {total} 条动态*\n"
    parts.append(footer)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(''.join(parts))

    size_kb = os.path.getsize(output_path) / 1024
    print(f"Done! Output: {output_path}")
    print(f"  Posts: {total}")
    print(f"  Size: {size_kb:.1f} KB")
    return output_path


def _get_ext(url):
    match = re.search(r'\.(jpg|jpeg|png|gif|webp)(\?|$)', url, re.IGNORECASE)
    return match.group(1).lower() if match else "jpg"


def main():
    parser = argparse.ArgumentParser(description='Build markdown from cichang page dumps')
    parser.add_argument('--input-dir', required=True, help='Directory containing page_*.txt files')
    parser.add_argument('--output', required=True, help='Output markdown file path')
    parser.add_argument('--name', required=True, help='Member display name')
    parser.add_argument('--member-id', required=True, help='Member ID')
    parser.add_argument('--image-dir', default='', help='Directory containing page_images_*.json (optional)')
    parser.add_argument('--image-output-dir', default='', help='Local directory containing downloaded images (optional)')
    args = parser.parse_args()

    print(f"Parsing pages from: {args.input_dir}")
    posts = parse_pages(args.input_dir)
    print(f"Found {len(posts)} unique posts")

    images_by_page = None
    if args.image_dir:
        print(f"\nLoading image metadata from: {args.image_dir}")
        images_by_page = load_images(args.image_dir)

    generate_markdown(
        posts, args.name, args.member_id, args.output,
        images_by_page=images_by_page,
        local_image_dir=args.image_output_dir or None
    )


if __name__ == '__main__':
    main()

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
import hashlib
import argparse
from datetime import datetime


def parse_pages(input_dir):
    """Parse all page_*.txt files and extract individual posts."""
    posts = []
    seen_keys = set()

    files = sorted([f for f in os.listdir(input_dir) if re.match(r'page_\d+\.txt$', f)])

    for fname in files:
        fpath = os.path.join(input_dir, fname)
        # Extract page number for associating images later
        page_match = re.search(r'(\d+)', fname)
        page_num = page_match.group(1) if page_match else None

        with open(fpath, 'r', encoding='utf-16') as f:
            lines = f.readlines()

        current_post = None
        post_index_on_page = 0  # Track which post we're on this page (for image mapping)

        for line in lines:
            line = line.rstrip('\n').rstrip('\r')
            if not line.strip():
                continue

            if any(skip in line for skip in ['返回', '首页', '登录', '注册', '扫码']):
                continue

            # Date pattern: start of a new post
            if re.match(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$', line):
                if current_post and current_post.get('content'):
                    dedup_key = _dedup_key(current_post)
                    if dedup_key not in seen_keys:
                        seen_keys.add(dedup_key)
                        posts.append(current_post)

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

    # Don't forget the last post
    if current_post and current_post.get('content'):
        dedup_key = _dedup_key(current_post)
        if dedup_key not in seen_keys:
            seen_keys.add(dedup_key)
            posts.append(current_post)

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


def _dedup_key(post):
    content_text = '\n'.join(post.get('content', []))
    return hashlib.md5(content_text[:200].encode('utf-8')).hexdigest()


def generate_markdown(posts, member_name, member_id, output_path, images_by_page=None, local_image_dir=None):
    """Generate final markdown file from parsed posts, with optional image embedding."""
    total = len(posts)

    header = f"""# {member_name} · 诺言社区全部动态

> 会员ID: **{member_id}** | 动态总数: **{total}** 条 | 导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 动态列表（按时间倒序）

"""

    parts = [header]

    # Track which page's images have been used (simple sequential assignment)
    page_img_counters = {}  # page_num -> next_image_index to use

    for idx, post in enumerate(posts, 1):
        date_str = post.get('date', '未知时间')
        tags_str = ''
        if post.get('tags'):
            tags_str = ' ' + ' '.join(post['tags'])

        part = f"### [{idx}] {date_str}{tags_str}\n\n"

        # Embed images for this post if available
        if images_by_page and post.get('_page') and post['_page'] in images_by_page:
            page_imgs = images_by_page[post['_page']]
            
            # Initialize or get counter for this page
            if post['_page'] not in page_img_counters:
                page_img_counters[post['_page']] = 0
            
            # Assign up to N images per post (heuristic: first post gets all page images,
            # subsequent posts on same page get remaining - but since we can't precisely 
            # map image-to-post position from text-only data, distribute evenly)
            img_start = page_img_counters[post['_page']]
            
            # Simple heuristic: assign 1-3 images per post based on content length
            content_len = sum(len(c) for c in post.get('content', []))
            imgs_per_post = min(5, max(1, content_len // 200)) if page_imgs else 0
            
            # But don't exceed what's left
            available = len(page_imgs) - img_start
            actual_count = min(imgs_per_post, max(1, available)) if available > 0 else 0
            
            if actual_count > 0:
                part += "<!-- images -->\n"
                for k in range(actual_count):
                    img_idx = img_start + k
                    if img_idx >= len(page_imgs):
                        break
                    img_info = page_imgs[img_idx]
                    img_url = img_info.get('url', '')
                    
                    if local_image_dir:
                        # Use local relative path
                        ext = _get_ext(img_url)
                        local_fname = f"p{post['_page']}_{img_idx:02d}.{ext}"
                        local_path = os.path.join(local_image_dir, local_fname)
                        if os.path.exists(local_path):
                            part += f"![动态图片]({local_fname})\n"
                        else:
                            part += f"![动态图片]({img_url})\n"
                    else:
                        part += f"![动态图片]({img_url})\n"
                
                page_img_counters[post['_page']] = img_start + actual_count
                part += "<!-- /images -->\n\n"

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

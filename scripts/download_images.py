# -*- coding: utf-8 -*-
"""
Download images from cichang dynamics export.
Reads image URLs from per-page JSON files and downloads them to an images/ directory.
Images are organized by page number.
Usage: python download_images.py --image-dir <dir_with_page_image_jsons> --output-dir <images_output_dir>
"""

import os
import re
import json
import argparse
import urllib.request
import urllib.error
import shutil
import tempfile
from http.client import IncompleteRead
from pathlib import Path
from urllib.parse import urlsplit

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://m.cichang.net/"
}


IMAGE_HOSTS = {"public.qn.cichang.net", "magnet-file.qn.cichang.net", "m.cichang.net"}


def image_extension(header):
    if header.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return ".webp"
    if header[4:12] in (b"ftypavif", b"ftypavis"):
        return ".avif"
    if header[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1"):
        return ".heic"
    return ""


def check_url(value, hosts):
    url = urlsplit(value)
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise ValueError("图片链接必须使用 HTTPS")
    if hosts is not None and (url.hostname not in hosts or url.port not in (443, None)):
        raise ValueError("图片链接不在磁场的媒体域名内")


class ImageRedirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl, self.hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_image(url, target, *, detect_extension=False, hosts=None):
    """Verify and stream an image to disk. Publish the file only after the response completes."""
    check_url(url, hosts)
    client = urllib.request.build_opener(ImageRedirects(hosts))
    request = urllib.request.Request(url, headers=HEADERS)
    temporary = None
    try:
        with client.open(request, timeout=12) as response:
            media_type = response.headers.get_content_type()
            header = response.read(32)
            extension = image_extension(header)
            if not extension or not (media_type.startswith("image/") or media_type == "application/octet-stream"):
                raise ValueError(f"响应不是受支持的图片（{media_type}）")
            destination = target.with_suffix(extension) if detect_extension else target
            with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as output:
                temporary = Path(output.name)
                output.write(header)
                shutil.copyfileobj(response, output, length=256 * 1024)
            size = response.headers.get("Content-Length")
            if size and temporary.stat().st_size != int(size):
                raise ValueError("下载的图片长度与响应不符")
        temporary.replace(destination)
        return destination
    except urllib.error.HTTPError as exc:
        exc.close()
        raise
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def download_image(url, save_path):
    for attempt in range(3):
        try:
            fetch_image(url, Path(save_path))
            return True
        except (OSError, IncompleteRead, ValueError) as exc:
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504):
                print(f"    FAILED: {exc}")
                return False
            if attempt == 2:
                print(f"    FAILED: {exc}")
    return False


def get_extension(url):
    """Determine file extension from URL."""
    # Try to get ext from URL path
    match = re.search(r'\.(jpg|jpeg|png|gif|webp)(\?|$)', url, re.IGNORECASE)
    if match:
        return match.group(1).lower()
    return "jpg"  # default


def main():
    parser = argparse.ArgumentParser(description='Download cichang dynamics images')
    parser.add_argument('--json-dir', required=True, help='Directory containing page_images_*.json files')
    parser.add_argument('--output-dir', required=True, help='Output directory for downloaded images')
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    json_files = sorted([f for f in os.listdir(args.json_dir) if f.startswith('page_images_') and f.endswith('.json')])
    
    total = 0
    success = 0
    failed = 0
    
    for jf in json_files:
        fpath = os.path.join(args.json_dir, jf)
        with open(fpath, 'r', encoding='utf-8-sig') as f:
            content = f.read().strip()
        
        # The JSON might be double-encoded (string containing JSON)
        try:
            data = json.loads(content)
            if isinstance(data, str):
                data = json.loads(data)
        except:
            continue
        
        images = data.get('pageImages', [])
        if not images:
            continue
        
        # Extract page number from filename like page_images_001.json
        page_match = re.search(r'(\d+)', jf)
        page_num = page_match.group(1) if page_match else "unknown"
        
        print(f"\nPage {page_num}: {len(images)} image(s)")
        
        for idx, img in enumerate(images):
            url = img.get('url', '')
            if not url:
                continue
            
            total += 1
            ext = get_extension(url)
            fname = f"p{page_num}_{idx:02d}.{ext}"
            save_path = os.path.join(args.output_dir, fname)
            
            print(f"  [{idx+1}/{len(images)}] {fname}")
            if download_image(url, save_path):
                success += 1
            else:
                failed += 1
    
    print(f"\n{'='*40}")
    print(f"Done! Total: {total}, Success: {success}, Failed: {failed}")
    print(f"Output: {args.output_dir}")


if __name__ == '__main__':
    main()

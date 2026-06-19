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
import ssl

# Create SSL context that doesn't verify (some CDNs have cert issues)
SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://m.cichang.net/"
}


def download_image(url, save_path):
    """Download a single image with retries."""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            response = urllib.request.urlopen(req, timeout=30, context=SSL_CTX)
            data = response.read()
            if len(data) < 1000:
                print(f"    WARNING: Very small file ({len(data)} bytes), might be error page")
            with open(save_path, 'wb') as f:
                f.write(data)
            return True
        except Exception as e:
            if attempt < max_retries - 1:
                continue
            print(f"    FAILED: {e}")
            return False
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

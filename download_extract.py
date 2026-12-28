#!/usr/bin/env python3
"""
Tải nhiều file .zip qua HTTPS và giải nén tự động.

Cách dùng:
  # 1) Mặc định: tự sinh 11 link data.flac.dev.01.zip ... dev.11.zip
  python download_extract.py

  # 2) Dùng danh sách link riêng (mỗi dòng 1 URL)
  python download_extract.py -l links.txt

  # Tùy chọn
  python download_extract.py -o ./speak_improve -j 3 --delete-zip

Tính năng:
  - Tải song song (-j), có retry
  - Resume: nếu đứt mạng, chạy lại sẽ tải tiếp phần còn thiếu (HTTP Range)
  - Bỏ qua file đã tải đủ / đã giải nén
  - Kiểm tra zip hợp lệ trước khi giải nén, chặn path traversal
"""
import argparse
import os
import sys
import time
import zipfile
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

BASE = "https://speak-and-improve-corpus-2025.s3.eu-west-1.amazonaws.com/audio/"
DEFAULT_URLS = [f"{BASE}data.flac.dev.{i:02d}.zip" for i in range(1, 12)]

CHUNK = 1024 * 1024  # 1 MB
print_lock = Lock()


def log(msg):
    with print_lock:
        print(msg, flush=True)


def remote_size(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers.get("Content-Length", 0))


def download(url, dest, retries=5):
    name = os.path.basename(dest)
    total = remote_size(url)

    for attempt in range(1, retries + 1):
        have = os.path.getsize(dest) if os.path.exists(dest) else 0
        if total and have == total:
            log(f"[OK]   {name} đã tải đủ ({total/1e6:.1f} MB)")
            return dest
        if total and have > total:  # file hỏng -> tải lại
            os.remove(dest)
            have = 0

        headers = {"Range": f"bytes={have}-"} if have else {}
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                # Server không hỗ trợ Range -> tải lại từ đầu
                mode = "ab" if (have and r.status == 206) else "wb"
                if mode == "wb":
                    have = 0
                done, last = have, time.time()
                with open(dest, mode) as f:
                    while True:
                        buf = r.read(CHUNK)
                        if not buf:
                            break
                        f.write(buf)
                        done += len(buf)
                        if time.time() - last > 5:
                            pct = f"{done/total*100:5.1f}%" if total else ""
                            log(f"[DL]   {name} {done/1e6:8.1f} MB {pct}")
                            last = time.time()
            if not total or os.path.getsize(dest) == total:
                log(f"[DONE] {name}")
                return dest
            raise IOError("tải chưa đủ dung lượng")
        except (urllib.error.URLError, IOError, TimeoutError) as e:
            wait = min(60, 2 ** attempt)
            log(f"[RETRY {attempt}/{retries}] {name}: {e} — chờ {wait}s")
            time.sleep(wait)
    raise RuntimeError(f"Không tải được {url}")


def safe_extract(zip_path, out_dir):
    out_dir = os.path.abspath(out_dir)
    with zipfile.ZipFile(zip_path) as z:
        bad = z.testzip()
        if bad:
            raise zipfile.BadZipFile(f"file lỗi trong zip: {bad}")
        for m in z.infolist():
            target = os.path.abspath(os.path.join(out_dir, m.filename))
            if not target.startswith(out_dir + os.sep) and target != out_dir:
                raise RuntimeError(f"đường dẫn không an toàn: {m.filename}")
        z.extractall(out_dir)


def process(url, zip_dir, out_dir, delete_zip):
    name = os.path.basename(url.split("?")[0])
    marker = os.path.join(zip_dir, name + ".extracted")
    if os.path.exists(marker):
        log(f"[SKIP] {name} đã giải nén trước đó")
        return name
    path = download(url, os.path.join(zip_dir, name))
    log(f"[UNZIP] {name} ...")
    safe_extract(path, out_dir)
    open(marker, "w").close()
    if delete_zip:
        os.remove(path)
    log(f"[EXTRACTED] {name}")
    return name


def main():
    p = argparse.ArgumentParser(description="Tải & giải nén nhiều file zip")
    p.add_argument("-l", "--links", help="file txt chứa danh sách URL")
    p.add_argument("-o", "--out", default="speak_improve_audio",
                   help="thư mục đích (mặc định: speak_improve_audio)")
    p.add_argument("-j", "--jobs", type=int, default=3, help="số luồng tải song song")
    p.add_argument("--delete-zip", action="store_true", help="xóa file zip sau khi giải nén")
    a = p.parse_args()

    if a.links:
        with open(a.links, encoding="utf-8") as f:
            urls = [u.strip() for u in f if u.strip() and not u.startswith("#")]
    else:
        urls = DEFAULT_URLS

    zip_dir = os.path.join(a.out, "_zips")
    os.makedirs(zip_dir, exist_ok=True)
    log(f"Tải {len(urls)} file vào {os.path.abspath(a.out)} với {a.jobs} luồng\n")

    failed = []
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = {ex.submit(process, u, zip_dir, a.out, a.delete_zip): u for u in urls}
        for fut in as_completed(futs):
            try:
                fut.result()
            except Exception as e:
                failed.append(futs[fut])
                log(f"[FAIL] {futs[fut]}: {e}")

    print(f"\nHoàn tất: {len(urls)-len(failed)}/{len(urls)} file.")
    if failed:
        print("Lỗi (chạy lại script để thử tiếp):")
        for u in failed:
            print("  ", u)
        sys.exit(1)


if __name__ == "__main__":
    main()

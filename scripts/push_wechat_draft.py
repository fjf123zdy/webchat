#!/usr/bin/env python3
"""Push a Markdown WeChat article into the Official Account draft box.

Credentials load order:
  1) process environment (WECHAT_APPID / WECHAT_APPSECRET)
  2) local file scripts/wechat.local.env (gitignored)

Optional:
  WECHAT_AUTHOR   (default: Carbon Path Observer)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


API_BASE = "https://api.weixin.qq.com/cgi-bin"
SCRIPT_DIR = Path(__file__).resolve().parent
LOCAL_ENV_FILE = SCRIPT_DIR / "wechat.local.env"


def die(msg: str, code: int = 1) -> None:
    print(msg, file=sys.stderr)
    raise SystemExit(code)


def load_local_env(path: Path = LOCAL_ENV_FILE) -> None:
    """Load KEY=VALUE pairs into os.environ if the key is not already set."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


def api_get(path: str, params: dict[str, str]) -> dict:
    query = urllib.parse.urlencode(params)
    url = f"{API_BASE}/{path}?{query}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_post_json(path: str, token: str, payload: dict) -> dict:
    url = f"{API_BASE}/{path}?access_token={urllib.parse.quote(token)}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_upload_image(token: str, image_path: Path) -> str:
    boundary = "----CursorWechatBoundary7MA4YWxkTrZu0gW"
    file_bytes = image_path.read_bytes()
    filename = image_path.name
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="media"; filename="{filename}"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
    url = (
        f"{API_BASE}/material/add_material"
        f"?access_token={urllib.parse.quote(token)}&type=image"
    )
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    if "media_id" not in result:
        die(f"Cover upload failed: {result}")
    return result["media_id"]


def md_to_wechat_html(md: str) -> tuple[str, str, str]:
    lines = md.splitlines()
    title = "未命名"
    body_lines: list[str] = []
    for line in lines:
        if line.startswith("# ") and title == "未命名":
            title = line[2:].strip()
            continue
        body_lines.append(line)

    # Drop source section URLs stay as text links in HTML.
    text = "\n".join(body_lines).strip()
    # Lead paragraph for digest: first non-empty non-heading paragraph.
    digest = ""
    for block in re.split(r"\n\s*\n", text):
        clean = block.strip()
        if not clean or clean.startswith("#") or clean.startswith("---"):
            continue
        digest = re.sub(r"[*_`]", "", clean)
        digest = digest.replace("**", "")
        digest = re.sub(r"\s+", " ", digest)
        digest = digest[:120]
        break

    html_parts: list[str] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line or line.strip() == "---":
            continue
        if line.startswith("## "):
            html_parts.append(
                f'<h2 style="font-size:18px;margin:24px 0 12px;color:#1f3d2b;">{line[3:].strip()}</h2>'
            )
            continue
        if line.startswith("### "):
            html_parts.append(
                f'<h3 style="font-size:16px;margin:18px 0 10px;color:#2c4a37;">{line[4:].strip()}</h3>'
            )
            continue
        if re.match(r"^\d+\.\s+", line):
            linked = re.sub(
                r"(https?://[^\s]+)",
                r'<a href="\1">\1</a>',
                line,
            )
            html_parts.append(
                f'<p style="font-size:14px;line-height:1.8;color:#555;margin:8px 0;">{linked}</p>'
            )
            continue
        # bold markers
        html_line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        html_line = re.sub(
            r"(https?://[^\s]+)",
            r'<a href="\1">\1</a>',
            html_line,
        )
        html_parts.append(
            f'<p style="font-size:16px;line-height:1.9;color:#222;margin:12px 0;">{html_line}</p>'
        )

    content = (
        '<section style="font-family:-apple-system,BlinkMacSystemFont,'
        "'PingFang SC','Microsoft YaHei',sans-serif;padding:0 4px;\">"
        + "".join(html_parts)
        + "</section>"
    )
    return title, digest, content


def make_cover(title: str, out_path: Path) -> None:
    width, height = 900, 500
    img = Image.new("RGB", (width, height), (28, 56, 42))
    draw = ImageDraw.Draw(img)
    # soft gradient band
    for y in range(height):
        tone = 28 + int(40 * y / height)
        draw.line([(0, y), (width, y)], fill=(tone, 70 + y // 20, 55 + y // 25))
    draw.rectangle([(40, 40), (width - 40, height - 40)], outline=(210, 230, 214), width=2)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
        small = font
    brand = "Carbon Path Observer"
    draw.text((70, 90), brand, fill=(220, 235, 224), font=small)
    # wrap title roughly by chars
    chars = list(title)
    rows: list[str] = []
    buf = ""
    for ch in chars:
        buf += ch
        if len(buf) >= 16:
            rows.append(buf)
            buf = ""
    if buf:
        rows.append(buf)
    y = 160
    for row in rows[:4]:
        draw.text((70, y), row, fill=(245, 250, 246), font=font)
        y += 48
    img.save(out_path, format="JPEG", quality=90)


def latest_article() -> Path:
    root = Path("outputs/carbon-policy-wechat")
    if not root.exists():
        die("No outputs/carbon-policy-wechat directory found.")
    runs = sorted([p for p in root.iterdir() if p.is_dir()], reverse=True)
    for run in runs:
        candidate = run / "article-01.md"
        if candidate.exists():
            return candidate
    die("No article-01.md found under outputs/carbon-policy-wechat.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Push Markdown article to WeChat draft box")
    parser.add_argument("--md", help="Path to article markdown")
    args = parser.parse_args()

    load_local_env()
    appid = os.environ.get("WECHAT_APPID", "").strip()
    secret = os.environ.get("WECHAT_APPSECRET", "").strip()
    author = os.environ.get("WECHAT_AUTHOR", "Carbon Path Observer").strip()
    if not appid or not secret:
        die(
            "Missing credentials. Set WECHAT_APPID/WECHAT_APPSECRET, "
            f"or create {LOCAL_ENV_FILE}."
        )

    md_path = Path(args.md) if args.md else latest_article()
    md_text = md_path.read_text(encoding="utf-8")
    title, digest, content = md_to_wechat_html(md_text)

    try:
        token_resp = api_get(
            "token",
            {
                "grant_type": "client_credential",
                "appid": appid,
                "secret": secret,
            },
        )
    except urllib.error.URLError as exc:
        die(f"Token request failed: {exc}")
    if "access_token" not in token_resp:
        die(f"Token error: {token_resp}")
    token = token_resp["access_token"]

    with tempfile.TemporaryDirectory() as tmp:
        cover = Path(tmp) / "cover.jpg"
        make_cover(title, cover)
        thumb_media_id = api_upload_image(token, cover)

    payload = {
        "articles": [
            {
                "title": title[:64],
                "author": author[:16],
                "digest": digest[:120],
                "content": content,
                "content_source_url": "",
                "thumb_media_id": thumb_media_id,
                "need_open_comment": 0,
                "only_fans_can_comment": 0,
            }
        ]
    }
    result = api_post_json("draft/add", token, payload)
    if result.get("errcode", 0) not in (0, None) and "media_id" not in result:
        die(f"Draft create failed: {result}")
    print(json.dumps({"ok": True, "article": str(md_path), "result": result}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

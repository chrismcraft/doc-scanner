#!/usr/bin/env python3
"""Doc Scanner - tiny save server for the Mac Mini (Python standard library only).

The scanner app sends finished PDFs here and this server writes them into a folder
that lives inside iCloud Drive, so they show up on every device.

Settings (environment variables):
  SCAN_TOKEN    password the app must send (required)
  SCAN_PORT     port to listen on inside the container, default 8788
  SCAN_ROOT     folder to save into (the iCloud Drive folder, mounted into the container), default /scans
  SCAN_ORIGINS  comma-separated sites allowed to call it, default https://chrismcraft.github.io
  SCAN_DEPTH    how many folder levels the app can choose from, default 3
"""
import hmac
import json
import os
import re
import sys
import unicodedata
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

TOKEN = os.environ.get("SCAN_TOKEN", "")
PORT = int(os.environ.get("SCAN_PORT", "8788"))
HOST = os.environ.get("SCAN_HOST", "0.0.0.0")
ROOT = Path(os.environ.get("SCAN_ROOT", "/scans")).resolve()
def norm_origin(o):
    """'https://Chrismcraft.github.io/doc-scanner/' -> 'https://chrismcraft.github.io' (browsers send only scheme + host)."""
    m = re.match(r"^\s*(https?://[^/\s]+)", o or "", re.I)
    return m.group(1).lower() if m else ""


ORIGINS = {norm_origin(o) for o in os.environ.get("SCAN_ORIGINS", "https://chrismcraft.github.io").split(",") if norm_origin(o)}
DEPTH = int(os.environ.get("SCAN_DEPTH", "3"))
MAX_BODY = 150 * 1024 * 1024

if not TOKEN:
    sys.exit("Set SCAN_TOKEN (the password) before starting.")

BAD_CHARS = re.compile(r'[\x00-\x1f/\\:*?"<>|]')


def clean_part(part):
    part = unicodedata.normalize("NFC", part)
    part = BAD_CHARS.sub("-", part).strip().strip(".").strip()
    return part[:120]


def safe_folder(rel):
    """Turn 'Bills/2026' into a path inside ROOT, refusing anything that escapes it."""
    parts = [clean_part(p) for p in (rel or "").replace("\\", "/").split("/")]
    parts = [p for p in parts if p and p not in (".", "..")]
    target = ROOT.joinpath(*parts).resolve() if parts else ROOT
    if target != ROOT and ROOT not in target.parents:
        raise ValueError("folder outside the save folder")
    return target


def safe_filename(name):
    name = clean_part(name or "")
    if name.lower().endswith(".pdf"):
        name = name[:-4].strip()
    return (name or "Scan " + datetime.now().strftime("%Y-%m-%d %H.%M")) + ".pdf"


def unique_path(folder, filename):
    path = folder / filename
    stem, n = path.stem, 2
    while path.exists():
        path = folder / f"{stem} ({n}).pdf"
        n += 1
    return path


def list_folders():
    out = []

    def walk(d, depth):
        try:
            entries = sorted(os.scandir(d), key=lambda e: e.name.lower())
        except OSError:
            return
        for e in entries:
            if e.name.startswith(".") or not e.is_dir(follow_symlinks=False):
                continue
            rel = os.path.relpath(e.path, ROOT).replace(os.sep, "/")
            out.append(rel)
            if depth < DEPTH:
                walk(e.path, depth + 1)

    walk(ROOT, 1)
    return out


class Handler(BaseHTTPRequestHandler):
    server_version = "DocScanner/1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (datetime.now().isoformat(timespec="seconds"), fmt % args))

    # Tailscale Serve with --set-path strips the prefix, but accept it either way.
    def route(self):
        path = self.path.split("?", 1)[0].rstrip("/")
        return re.sub(r"^/scan(?=/|$)", "", path) or "/"

    def origin_ok(self):
        origin = self.headers.get("Origin")
        return None if origin is None else norm_origin(origin) in ORIGINS

    def cors(self):
        origin = self.headers.get("Origin", "")
        if self.origin_ok() is False:
            self.log_message("refused site %s (allowed: %s; change SCAN_ORIGINS in .env)", origin, ", ".join(sorted(ORIGINS)))
        if self.origin_ok():
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, X-Folder, X-Filename")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Access-Control-Max-Age", "86400")

    def reply(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def authed(self):
        got = self.headers.get("Authorization", "")
        ok = hmac.compare_digest(got.encode(), ("Bearer " + TOKEN).encode())
        if not ok:
            self.reply(401, {"error": "wrong password"})
        return ok

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        r = self.route()
        if r == "/health":
            return self.reply(200, {"ok": True, "root_ok": ROOT.is_dir(), "site_ok": self.origin_ok()})
        if r == "/folders":
            if not self.authed():
                return
            if not ROOT.is_dir():
                return self.reply(500, {"error": f"save folder {ROOT} is missing"})
            return self.reply(200, {"folders": list_folders()})
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        r = self.route()
        if r != "/save":
            return self.reply(404, {"error": "not found"})
        if not self.authed():
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            return self.reply(413, {"error": "empty or too large"})
        data = self.rfile.read(length)
        if not data.startswith(b"%PDF"):
            return self.reply(400, {"error": "not a PDF"})
        try:
            folder = safe_folder(unquote(self.headers.get("X-Folder", "")))
        except ValueError as e:
            return self.reply(400, {"error": str(e)})
        filename = safe_filename(unquote(self.headers.get("X-Filename", "")))
        try:
            folder.mkdir(parents=True, exist_ok=True)
            path = unique_path(folder, filename)
            tmp = path.with_name("." + path.name + ".part")
            tmp.write_bytes(data)
            os.replace(tmp, path)
        except OSError as e:
            return self.reply(500, {"error": f"could not write file: {e}"})
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        self.log_message("saved %s (%d KB)", rel, len(data) // 1024)
        self.reply(200, {"ok": True, "saved": rel})


if __name__ == "__main__":
    if not ROOT.is_dir():
        print(f"Warning: save folder {ROOT} does not exist yet", file=sys.stderr)
    print(f"Doc Scanner save server on {HOST}:{PORT}, saving into {ROOT}, allowing {', '.join(sorted(ORIGINS))}", file=sys.stderr)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()

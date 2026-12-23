#!/usr/bin/env python3
"""SIGMAX PC server (stage 1): version API + request logger.

Run on the user's PC:   python server.py
Then point the game at this PC via localConfig (verAddr / CDNAddr / serverUrl
= http://<PC-LAN-IP>:8080/). Every request the game makes is LOGGED — this is
also our diagnostic for discovering which URLs the launcher/version flow hits.

Responses:
  * version-API style requests (root path or ?...)  -> HttpVerInfo JSON
    (schema from IL2CPP metadata: HttpVerInfo, 49 fields)
  * everything else                                 -> 200 + logged (body logged
    too), so we can learn the expected formats (fileinfo etc.) from traffic.
"""
import json
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080


def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.255.255", 1))  # no packet actually sent
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


MY_IP = lan_ip()
LOG_F = open("pc_server_requests.log", "a", encoding="utf-8")


def log(line: str) -> None:
    stamp = time.strftime("%H:%M:%S")
    print(line, flush=True)
    LOG_F.write(f"[{stamp}] {line}\n")
    LOG_F.flush()


def http_ver_info(base: str) -> dict:
    """Response schema = exact HttpVerInfo field list from metadata.
    `base` = externally visible base URL of this server (from request Host)."""
    MY = base  # e.g. https://xxxx-8080.app.github.dev or http://192.168.1.5:8080
    info = {k: None for k in HTTP_VER_INFO_FIELDS}
    info.update({
        "code": 0,
        "is_server_open": 1,
        "is_firewall_open": 1,
        "is_review_server": 0,
        "remote_version": 83,
        "remote_option_version": 83,
        "remote_option_version_astc": 83,
        "force_to_restart_app": 0,
        "is_update_btn_show": 0,
        "server_url": f"{MY}/gs/",
        "cdn_url": f"{MY}/cdn/",
        "backup_cdn_url": f"{MY}/cdn/",
        "core_url": f"{MY}/core/",
        "img_cdn_url": f"{MY}/cdn/",
        "billboard_cdn_url": f"{MY}/cdn/",
        "network_log_server": f"{MY}/log/",
        "web_log_server": f"{MY}/log/",
        "web_url": f"{MY}/web/",
        "patchnote_url": f"{MY}/patch/",
        "appstore_url": "",
        "country_code": "BD",
        "client_ip": "127.0.0.1",
        "maintenance_region": "",
        "maintenance_announcement": "",
        "maintenance_ip_region": "",
        "need_check_ip_list": 0,
        "need_track_hotupdate": 0,
        "min_hint_size": 0,
        "max_store": 0, "max_web": 0, "max_video": 0,
        "gdpr_version": "",
        "login_failed_count": 0,
        "test_url": "",
        "core_ip_list": "",
        "is_use_multi_download": 0,
        "use_login_optional_download": 0,
        "use_background_download": 0,
        "use_background_download_lobby": 0,
        "use_backgound_download_mem_thredshold": 0,
        "sigma_login": 0,
        "sigma_switch": 0,
        "enable_clear_mem_when_autopause": 0,
        "space_required_in_GB": 0,
        "sigma_backup_url": "",
        "login_download_optionalpack": 0,
        "gamevar": "{}",
    })
    return info


HTTP_VER_INFO_FIELDS = [
    "code", "is_server_open", "is_firewall_open", "need_track_hotupdate", "min_hint_size",
    "billboard_cdn_url", "billboard_msg", "patchnote_url", "web_url", "billboard_bg_url",
    "max_store", "max_web", "max_video", "remote_version", "remote_option_version",
    "remote_option_version_astc", "cdn_url", "backup_cdn_url", "server_url",
    "is_review_server", "appstore_url", "force_to_restart_app", "country_code",
    "gdpr_version", "client_ip", "maintenance_announcement", "maintenance_region",
    "need_check_ip_list", "network_log_server", "web_log_server", "login_failed_count",
    "test_url", "img_cdn_url", "core_url", "core_ip_list", "is_update_btn_show",
    "is_use_multi_download", "use_login_optional_download", "use_background_download",
    "use_background_download_lobby", "use_backgound_download_mem_thredshold",
    "sigma_login", "sigma_switch", "enable_clear_mem_when_autopause",
    "space_required_in_GB", "sigma_backup_url", "login_download_optionalpack",
    "gamevar", "maintenance_ip_region",
]


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _reply(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _handle(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body_in = self.rfile.read(length) if length else b""
        host = self.headers.get("Host", f"{MY_IP}:{PORT}")
        scheme = "https" if "github.dev" in host or self.headers.get("X-Forwarded-Proto") == "https" else "http"
        base = f"{scheme}://{host}"
        log(f"{self.command} {self.path} UA={self.headers.get('User-Agent','')[:80]} "
            f"body={body_in[:300]!r}")
        # version-API-ish: root or query containing version-ish keys -> HttpVerInfo
        path = self.path.split("?")[0].rstrip("/")
        if path in ("", "/ver", "/version", "/api", "/version.playsigmax.com"):
            payload = json.dumps(http_ver_info(base)).encode()
            log("  -> serving HttpVerInfo JSON")
            self._reply(200, payload, "application/json")
            return
        # default: acknowledge + log (we learn real formats from requests)
        self._reply(200, b"ok", "text/plain")

    def do_GET(self):
        self._handle()

    def do_POST(self):
        self._handle()

    def do_HEAD(self):
        self._handle()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"SIGMAX PC server on :{PORT}  (LAN IP {MY_IP})")
    print(f"Point the game at:  http://{MY_IP}:{PORT}/")
    print(f"Log: pc_server_requests.log")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

"""Official Path of Exile 2 OAuth 2.1 PKCE public desktop client."""
from __future__ import annotations

import base64
import hashlib
import html
import http.server
import re
import secrets
import threading
import time
import urllib.parse
import webbrowser

import requests

from . import __version__, config, pob
from .items import WEAPON_SWAP_SLOTS, Item, extract_stats, infer_item_class

AUTH_URL = "https://www.pathofexile.com/oauth/authorize"
TOKEN_URL = "https://www.pathofexile.com/oauth/token"
API_BASE = "https://api.pathofexile.com"
SCOPES = "account:profile account:characters"

INVENTORY_SLOT_MAP = {
    "Helm": "Helmet",
    "Helmet": "Helmet",
    "BodyArmour": "Body Armour",
    "Gloves": "Gloves",
    "Boots": "Boots",
    "Amulet": "Amulet",
    "Ring": "Ring 1",
    "Ring2": "Ring 2",
    "Belt": "Belt",
    "Weapon": "Weapon 1",
    "Offhand": "Weapon 2",
    "Weapon2": "Weapon 1 Swap",
    "Offhand2": "Weapon 2 Swap",
}

FRAME_RARITY = {
    0: "Normal",
    1: "Magic",
    2: "Rare",
    3: "Unique",
    9: "Relic",
}


class OAuthError(Exception):
    pass


def user_agent(settings) -> str:
    cid = (settings.oauth_client_id or "unregistered").strip()
    email = (settings.oauth_contact_email or "local-user").strip()
    return f"OAuth {cid}/{__version__} (contact: {email})"


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _clean_ggg_markup(text: str) -> str:
    """Strip PoE2 bracket markup like [Spirit|Spirit] -> Spirit."""
    return re.sub(r"\[(?:[^|\]]+\|)?([^\]]+)\]", r"\1", str(text))


def authorize(settings, timeout: int = 180) -> dict:
    """Run OAuth 2.1 Authorization Code + PKCE loopback flow in the user's browser."""
    client_id = (settings.oauth_client_id or "").strip()
    if not client_id:
        raise OAuthError("OAuth Client ID is not configured.")

    code_verifier = _b64url(secrets.token_bytes(48))
    code_challenge = _b64url(hashlib.sha256(code_verifier.encode("ascii")).digest())
    state = secrets.token_hex(16)
    result: dict = {}
    done = threading.Event()

    class CallbackHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != "/callback":
                self.send_response(404)
                self.end_headers()
                return
            qs = urllib.parse.parse_qs(parsed.query)
            if "error" in qs:
                result["error"] = qs.get("error_description", qs["error"])[0]
            elif qs.get("state", [""])[0] != state:
                result["error"] = "Invalid OAuth state parameter."
            elif "code" not in qs:
                result["error"] = "Missing authorization code."
            else:
                result["code"] = qs["code"][0]

            ok = "code" in result
            msg = "Authorization successful! You can close this tab." if ok else f"Authorization failed: {result.get('error', '')}"
            color = "#5b9a62" if ok else "#e06a6c"
            body = (
                "<!doctype html><html><head><meta charset='utf-8'><title>PoE2 Advisor</title></head>"
                "<body style='background:#141416;color:#eeeeee;font-family:Segoe UI,sans-serif;"
                "display:flex;align-items:center;justify-content:center;height:100vh;margin:0'>"
                f"<div style='background:#1b1b1e;border:1px solid #2c2c31;border-radius:8px;padding:28px 36px;text-align:center'>"
                f"<h2 style='margin:0 0 8px;color:{color}'>PoE2 Advisor</h2>"
                f"<p style='margin:0;color:#aaaaaa'>{html.escape(msg)}</p></div></body></html>"
            ).encode("utf-8")
            self.send_response(200 if ok else 400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            done.set()

        def log_message(self, format, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), CallbackHandler)
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}/callback"
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()
    try:
        params = urllib.parse.urlencode({
            "client_id": client_id,
            "response_type": "code",
            "scope": SCOPES,
            "state": state,
            "redirect_uri": redirect_uri,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        })
        webbrowser.open(f"{AUTH_URL}?{params}")
        if not done.wait(timeout=timeout):
            raise OAuthError("OAuth login timed out. Please try again.")
    finally:
        server.shutdown()
        server.server_close()

    if "error" in result:
        raise OAuthError(result["error"])

    r = requests.post(
        TOKEN_URL,
        headers={"User-Agent": user_agent(settings), "Content-Type": "application/x-www-form-urlencoded"},
        data={
            "client_id": client_id,
            "grant_type": "authorization_code",
            "code": result["code"],
            "redirect_uri": redirect_uri,
            "code_verifier": code_verifier,
        },
        timeout=25,
    )
    if r.status_code >= 400:
        raise OAuthError(f"Token exchange failed (HTTP {r.status_code}): {r.text[:300]}")
    tok = r.json()
    settings.oauth_access_token = tok.get("access_token", "")
    settings.oauth_refresh_token = tok.get("refresh_token", settings.oauth_refresh_token)
    settings.oauth_token_expiry = time.time() + float(tok.get("expires_in", 36000))
    config.save(settings)
    return tok


def ensure_token(settings) -> str:
    """Return a valid access token, refreshing if needed."""
    if not settings.oauth_access_token:
        raise OAuthError("Not signed in to Path of Exile.")
    if time.time() >= float(settings.oauth_token_expiry or 0) - 60:
        if not settings.oauth_refresh_token:
            raise OAuthError("Session expired. Please sign in again.")
        r = requests.post(
            TOKEN_URL,
            headers={"User-Agent": user_agent(settings), "Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_id": settings.oauth_client_id.strip(),
                "grant_type": "refresh_token",
                "refresh_token": settings.oauth_refresh_token,
            },
            timeout=25,
        )
        if r.status_code >= 400:
            raise OAuthError(f"Token refresh failed (HTTP {r.status_code}): {r.text[:300]}")
        tok = r.json()
        settings.oauth_access_token = tok.get("access_token", "")
        settings.oauth_refresh_token = tok.get("refresh_token", settings.oauth_refresh_token)
        settings.oauth_token_expiry = time.time() + float(tok.get("expires_in", 36000))
        config.save(settings)
    return settings.oauth_access_token


def list_characters(settings) -> list[dict]:
    """List PoE2 characters via official GGG API."""
    token = ensure_token(settings)
    r = requests.get(
        f"{API_BASE}/character/poe2",
        headers={"Authorization": f"Bearer {token}", "User-Agent": user_agent(settings)},
        timeout=25,
    )
    if r.status_code >= 400:
        raise OAuthError(f"Failed to list characters (HTTP {r.status_code}): {r.text[:300]}")
    raw = r.json().get("characters", [])
    return [
        {
            "name": c.get("name", ""),
            "class": c.get("class", ""),
            "league": c.get("league", ""),
            "level": int(c.get("level") or 1),
        }
        for c in raw
    ]


def _parse_ggg_item(raw: dict) -> Item:
    rarity = FRAME_RARITY.get(int(raw.get("frameType", 0)), "Normal")
    name = _clean_ggg_markup(raw.get("name") or "")
    base = _clean_ggg_markup(raw.get("baseType") or raw.get("typeLine") or "")
    if not name:
        name = base
    props = {}
    for p in raw.get("properties") or []:
        pname = _clean_ggg_markup(p.get("name") or "")
        vals = p.get("values") or []
        if pname and vals and vals[0]:
            props[pname] = _clean_ggg_markup(str(vals[0][0]))
    implicits = [
        _clean_ggg_markup(m)
        for key in ("implicitMods", "enchantMods", "runeMods")
        for m in (raw.get(key) or [])
    ]
    explicits = [
        _clean_ggg_markup(m)
        for key in ("explicitMods", "fracturedMods", "desecratedMods", "craftedMods")
        for m in (raw.get(key) or [])
    ]
    runes = [_clean_ggg_markup(m) for m in (raw.get("runeMods") or [])]
    sockets_raw = raw.get("sockets") or []
    sockets_str = " ".join("S" for _ in sockets_raw) if isinstance(sockets_raw, list) else str(sockets_raw or "")
    it = Item(
        rarity=rarity,
        name=name,
        base=base,
        item_class="",
        item_level=int(raw.get("ilvl") or 0),
        properties=props,
        implicits=implicits,
        explicits=explicits,
        corrupted=bool(raw.get("corrupted")),
        sockets=sockets_str,
        runes=runes,
    )
    it.item_class = infer_item_class(it) or _clean_ggg_markup(raw.get("inventoryId") or "")
    return it


def _gem_level(raw_gem: dict) -> int:
    for p in raw_gem.get("properties") or []:
        if p.get("name") == "Level":
            vals = p.get("values") or []
            if vals and vals[0]:
                m = re.search(r"\d+", str(vals[0][0]))
                if m:
                    return int(m.group())
    return 1


def parse_ggg_character(data: dict) -> pob.Build:
    """Convert raw GET /character/poe2/<name> JSON payload into a pob.Build."""
    from .tree import normalize_class_ascendancy
    char = data.get("character") if isinstance(data.get("character"), dict) else data
    cls_name, asc_name = normalize_class_ascendancy(
        str(char.get("class") or ""),
        str(char.get("ascendancyClass") or ""),
    )
    b = pob.Build(
        name=str(char.get("name") or ""),
        level=int(char.get("level") or 1),
        class_name=cls_name,
        ascendancy=asc_name,
        main_group_index=1,
    )

    for raw_it in char.get("equipment") or []:
        inv = str(raw_it.get("inventoryId") or "")
        slot = INVENTORY_SLOT_MAP.get(inv)
        if not slot:
            continue
        b.items[slot] = _parse_ggg_item(raw_it)

    for sk in char.get("skills") or []:
        gname = _clean_ggg_markup(sk.get("typeLine") or sk.get("name") or "")
        if not gname:
            continue
        gems = [pob.Gem(name=gname, level=_gem_level(sk), support=False)]
        for sup in sk.get("socketedItems") or []:
            sname = _clean_ggg_markup(sup.get("typeLine") or sup.get("name") or "")
            if sname:
                gems.append(pob.Gem(name=sname, level=_gem_level(sup), support=True))
        b.skills.append(pob.SkillGroup(gems=gems))

    passives = char.get("passives") or {}
    nodes: list[int] = []
    for h in passives.get("hashes") or []:
        if str(h).isdigit():
            nodes.append(int(h))
    specs = passives.get("specialisations") or {}
    if isinstance(specs, dict):
        for arr in specs.values():
            if isinstance(arr, list):
                for h in arr:
                    if str(h).isdigit() and int(h) not in nodes:
                        nodes.append(int(h))
    b.nodes = nodes

    # Compute rough fallback stats from gear (GGG API does not return PoB-computed totals)
    sums = {"fire_res": 0, "cold_res": 0, "lightning_res": 0, "chaos_res": 0, "life": 0, "es": 0}
    for slot, it in b.items.items():
        if slot in WEAPON_SWAP_SLOTS:
            continue
        st = extract_stats(it)
        for k in sums:
            sums[k] += st.get(k, 0)
    b.stats["FireResist"] = str(sums["fire_res"])
    b.stats["ColdResist"] = str(sums["cold_res"])
    b.stats["LightningResist"] = str(sums["lightning_res"])
    b.stats["ChaosResist"] = str(sums["chaos_res"])
    b.stats["Life"] = str(50 + b.level * 12 + sums["life"])
    if sums["es"]:
        b.stats["EnergyShield"] = str(sums["es"])
    b.notes = "Imported from official GGG PoE2 API (raw gear/skills/passives; totals are rough estimates, not PoB-computed)."
    return b


def fetch_character(settings, name: str) -> pob.Build:
    token = ensure_token(settings)
    enc = urllib.parse.quote(name, safe="")
    r = requests.get(
        f"{API_BASE}/character/poe2/{enc}",
        headers={"Authorization": f"Bearer {token}", "User-Agent": user_agent(settings)},
        timeout=25,
    )
    if r.status_code >= 400:
        raise OAuthError(f"Failed to fetch character '{name}' (HTTP {r.status_code}): {r.text[:300]}")
    return parse_ggg_character(r.json())


def ggg_email_template(contact_email: str = "") -> str:
    email = contact_email.strip() or "<your-email@example.com>"
    return f"""To: oauth@grindinggear.com
Subject: OAuth 2.1 Public Client Registration Request - PoE2 Advisor

Hello Grinding Gear Games API Team,

I would like to register a public OAuth 2.1 desktop client for Path of Exile 2:

- Application Name: PoE2 Advisor
- Client Type: Public Client (Desktop application, PKCE with S256 required)
- Redirect URI: http://127.0.0.1/callback (loopback with ephemeral port)
- Requested Scopes: account:profile account:characters
- Description: Free, non-commercial, open-source desktop companion tool (MIT License, https://github.com/LipkeTiesto/poe2-advisor) that lets users read their own PoE2 characters (equipment, skills, and passive tree) for build advice, resistance checks, and official PoE2 trade links. Strictly read-only: no automation or macros, no game memory reading, clipboard reads happen only on manual user Ctrl+C, strict rate-limit compliance, and includes GGG's required third-party notice in the UI and README.
- User-Agent Format: OAuth <client_id>/{__version__} (contact: {email})
- Contact Email: {email}

Thank you very much for your time!

Best regards,
"""

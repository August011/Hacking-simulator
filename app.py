import base64
import binascii
import datetime as dt
import json
import os
import random
import sqlite3
from functools import wraps

from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "change_me_in_production"
DB_PATH = os.path.join(app.root_path, "club.db")
MISSION_TYPES = ["website_hack", "personal_device_hack", "server_hack", "company_big_hack"]


TOOLS_STORE = {
    "curl": {"name": "curl", "price": 800, "type": "Web Requests", "description": "Send simulated HTTP requests in the training terminal."},
    "httpx": {"name": "httpx", "price": 1400, "type": "Recon", "description": "Probe simulated hosts and response signatures."},
    "subfinder": {"name": "subfinder", "price": 1700, "type": "Recon", "description": "Find simulated subdomains in mission environments."},
    "katana": {"name": "katana", "price": 2400, "type": "Crawler", "description": "Crawl simulated routes and uncover hidden paths."},
    "nmap": {"name": "nmap", "price": 2600, "type": "Network", "description": "Run safe, simulated service discovery scans."},
    "nc": {"name": "nc", "price": 2200, "type": "Network", "description": "Practice basic socket operations in sandboxed missions."},
    "sqlmap": {"name": "sqlmap", "price": 4200, "type": "Exploit Sim", "description": "Use simulated injection testing against challenge targets only."},
    "ffuf": {"name": "ffuf", "price": 3800, "type": "Fuzzing", "description": "Simulate wordlist fuzzing for hidden files and paths."},
    "jwt-tool": {"name": "jwt-tool", "price": 4600, "type": "Token Analysis", "description": "Decode and inspect JWT structures in sandbox missions."},
    "hydra-sim": {"name": "hydra-sim", "price": 5200, "type": "Credential Audit", "description": "Simulate credential attack testing against training services."},
    "hashcat-sim": {"name": "hashcat-sim", "price": 5600, "type": "Password Recovery", "description": "Simulate hash cracking workflows in controlled labs."},
    "masscan-lite": {"name": "masscan-lite", "price": 4800, "type": "Fast Scanner", "description": "Simulate high-speed port discovery in sandbox environments."},
    "enum4linux-ng": {"name": "enum4linux-ng", "price": 4300, "type": "Service Enum", "description": "Simulate SMB/user enumeration in device/server labs."},
}

CREW_STORE = {
    "script-kid": {"name": "Script Kid", "cost": 1200, "role": "Automation Bot", "description": "Helps automate simple parsing tasks."},
    "packet-raven": {"name": "Packet Raven", "cost": 2800, "role": "Network Analyst", "description": "Required for advanced network missions."},
    "ghost-daemon": {"name": "Ghost Daemon", "cost": 4500, "role": "Exploit Specialist", "description": "Required for top-tier simulated exploit chains."},
    "forensics-owl": {"name": "Forensics Owl", "cost": 5200, "role": "Log Analyst", "description": "Reconstructs event timelines and token fragments."},
    "payload-smith": {"name": "Payload Smith", "cost": 6800, "role": "Payload Engineer", "description": "Needed for advanced chained exploit simulations."},
    "cipher-sage": {"name": "Cipher Sage", "cost": 8200, "role": "Crypto Specialist", "description": "Required for multi-layer encoding challenge missions."},
}

MISSIONS = {
    "m1-source-scout": {
        "mission_type": "website_hack",
        "title": "Source Scout", "difficulty": 1, "reward": 1000,
        "objective": "Find the token hidden in page source.",
        "briefing": "A debug comment leaked a mission key.",
        "techniques": ["HTML Source Review", "Comment Enumeration"],
        "intel_cost": 300, "intel": "Check HTML comments; the key format is scout-###.",
        "clues": [{"type": "hint", "content": "Inspect source comments."}, {"type": "comment", "content": "mission-key: scout-731"}],
        "answer": "scout-731", "required_tools": [], "required_crew": [], "depends_on": [], "reuse": [],
    },
    "m2-archive-trace": {
        "mission_type": "website_hack",
        "title": "Archive Trace", "difficulty": 2, "reward": 1800,
        "objective": "Recover a phrase from an archived endpoint.",
        "briefing": "A hidden archive endpoint contains an encoded clue.",
        "techniques": ["Hidden Route Discovery", "Base64 Decoding"],
        "intel_cost": 500, "intel": "Use the hidden /lab/archive-7 route and decode base64 output.",
        "clues": [{"type": "hint", "content": "There is a hidden route under /lab/."}, {"type": "decode", "content": "Y2hlY2twb2ludC1vbmU="}],
        "answer": "checkpoint-one", "required_tools": ["curl"], "required_crew": [], "depends_on": ["m1-source-scout"], "reuse": ["m1 source-comment discipline"],
    },
    "m3-header-hunt": {
        "mission_type": "website_hack",
        "title": "Header Hunt", "difficulty": 3, "reward": 2600,
        "objective": "Identify the vulnerable host signature.",
        "briefing": "A response header leak reveals the mission key fragment.",
        "techniques": ["Header Recon", "HTTP Service Fingerprinting"],
        "intel_cost": 700, "intel": "Simulated probe target: lab-app.internal -> look for X-Lab-Key.",
        "clues": [{"type": "hint", "content": "Probe simulated hosts using your recon tools."}],
        "answer": "hdr-lab-909", "required_tools": ["httpx"], "required_crew": ["script-kid"], "depends_on": ["m2-archive-trace"], "reuse": ["m2 host path discovery"],
    },
    "m4-subdomain-sweep": {
        "mission_type": "personal_device_hack",
        "title": "Subdomain Sweep", "difficulty": 4, "reward": 3600,
        "objective": "Map simulated subdomains and recover a secret path.",
        "briefing": "One subdomain points to the key material.",
        "techniques": ["Subdomain Enumeration", "Pattern Analysis"],
        "intel_cost": 900, "intel": "The right subdomain contains 'ops-gateway'.",
        "clues": [{"type": "hint", "content": "Mission key prefix is ops-"}],
        "answer": "ops-gateway-22", "required_tools": ["subfinder"], "required_crew": ["script-kid"], "depends_on": ["m3-header-hunt"], "reuse": ["m3 header signature strategy"],
    },
    "m5-route-crawler": {
        "mission_type": "server_hack",
        "title": "Route Crawler", "difficulty": 5, "reward": 5000,
        "objective": "Crawl the training web app and find hidden route token.",
        "briefing": "Deeper routes expose environment tags in this simulated target.",
        "techniques": ["Web Crawling", "Endpoint Correlation"],
        "intel_cost": 1200, "intel": "Focus on /api/internal/dev-notes in the simulation narrative.",
        "clues": [{"type": "hint", "content": "Use crawler output and watch for 'token=' strings."}],
        "answer": "route-token-5x", "required_tools": ["katana", "curl"], "required_crew": ["packet-raven"], "depends_on": ["m4-subdomain-sweep"], "reuse": ["m4 path naming conventions"],
    },
    "m6-service-map": {
        "mission_type": "server_hack",
        "title": "Service Map", "difficulty": 6, "reward": 7000,
        "objective": "Map services and derive the admin passphrase.",
        "briefing": "Service metadata in the sandbox reveals the answer pattern.",
        "techniques": ["Service Enumeration", "Port-Based Logic"],
        "intel_cost": 1500, "intel": "Admin phrase is built as svc-<port>-core where port is unusual.",
        "clues": [{"type": "hint", "content": "The correct port is not 22 or 80."}],
        "answer": "svc-8443-core", "required_tools": ["nmap", "nc"], "required_crew": ["packet-raven"], "depends_on": ["m5-route-crawler"], "reuse": ["m5 hidden-service route context"],
    },
    "m7-socket-pivot": {
        "mission_type": "personal_device_hack",
        "title": "Socket Pivot", "difficulty": 7, "reward": 9500,
        "objective": "Complete a simulated pivot chain across two nodes.",
        "briefing": "You need crew coordination and network tools to pass.",
        "techniques": ["Socket Pivoting", "Multi-Host Correlation"],
        "intel_cost": 1800, "intel": "Pivot key has format pivot-<node>-<node> with nodes alpha and gamma.",
        "clues": [{"type": "hint", "content": "Combine node labels from terminal scan output."}],
        "answer": "pivot-alpha-gamma", "required_tools": ["nmap", "nc", "httpx"], "required_crew": ["packet-raven", "ghost-daemon"], "depends_on": ["m6-service-map"], "reuse": ["m6 service map and ports"],
    },
    "m8-exploit-chain-sim": {
        "mission_type": "server_hack",
        "title": "Exploit Chain (Sim)", "difficulty": 8, "reward": 13000,
        "objective": "Run a full simulated chain in the sandbox and capture final key.",
        "briefing": "Final challenge: recon, crawl, and exploit simulation in one mission.",
        "techniques": ["Chained Recon", "Injection Simulation", "Route Correlation"],
        "intel_cost": 2200, "intel": "Final token ends with '-omega'. Requires full toolkit and full crew.",
        "clues": [{"type": "hint", "content": "Use the terminal training outputs from each tool."}],
        "answer": "chain-sim-omega", "required_tools": ["nmap", "nc", "curl", "httpx", "subfinder", "katana", "sqlmap", "masscan-lite"], "required_crew": ["script-kid", "packet-raven", "ghost-daemon"], "depends_on": ["m7-socket-pivot"], "reuse": ["m2/m5/m6 chaining"],
    },
    "m9-compound-archive-fuzz": {
        "mission_type": "server_hack",
        "title": "Compound Archive Fuzz", "difficulty": 9, "reward": 18000,
        "objective": "Reuse old clues: decode archived token and combine with fuzzed path tag.",
        "briefing": "This mission combines lessons from Mission 2 and Mission 5 into one chain.",
        "techniques": ["Base64 Reuse", "Wordlist Fuzzing (Sim)", "Multi-Step Key Assembly"],
        "intel_cost": 2600, "intel": "Use b64d on the source comment. Then append the hidden path tag.",
        "clues": [{"type": "hint", "content": "Part A comes from a Base64 value hidden in page source."}, {"type": "hint", "content": "Part B comes from ffuf simulation output: path-tag=delta9."}, {"type": "comment", "content": "encoded-old: Y2hlY2twb2ludC1vbmU="}, {"type": "decode", "content": "Combine as <decoded>-<path-tag>"}],
        "answer": "checkpoint-one-delta9", "required_tools": ["curl", "katana", "ffuf", "enum4linux-ng"], "required_crew": ["packet-raven", "forensics-owl"], "depends_on": ["m8-exploit-chain-sim", "m2-archive-trace", "m5-route-crawler"], "reuse": ["m2 base64 output", "m5 crawler path patterns"],
    },
    "m10-legacy-fusion-op": {
        "mission_type": "company_big_hack",
        "title": "Legacy Fusion Operation", "difficulty": 10, "reward": 26000,
        "objective": "Fuse multiple previous mission outputs into a final operation key.",
        "briefing": "Hardest challenge: combine source, header, service, and token analysis artifacts.",
        "techniques": ["Recon", "Scanning", "Exploitation Simulation", "Cross-Mission Correlation", "JWT Inspection (Sim)", "Layered Key Construction"],
        "intel_cost": 3400, "intel": "Chain format: <m1>-<m3>-<m6-port>-<jwt-role>. m6 port is 8443, jwt role is club-admin.",
        "clues": [{"type": "hint", "content": "Take key from Mission 1 and Mission 3 outputs."}, {"type": "hint", "content": "Extract role from jwt-tool decode simulation."}, {"type": "comment", "content": "legacy-chain format is strict and lowercase."}],
        "answer": "scout-731-hdr-lab-909-8443-club-admin", "required_tools": ["nmap", "httpx", "jwt-tool", "sqlmap", "hydra-sim", "hashcat-sim", "masscan-lite"], "required_crew": ["ghost-daemon", "payload-smith", "cipher-sage"], "depends_on": ["m9-compound-archive-fuzz", "m1-source-scout", "m3-header-hunt", "m6-service-map", "m7-socket-pivot"], "reuse": ["m1 + m3 + m6 + jwt-tool synthesis", "website + device + server chain integration"],
    },
    "m11-corp-perimeter-collapse": {
        "mission_type": "company_big_hack",
        "title": "Corp Perimeter Collapse", "difficulty": 11, "reward": 36000,
        "objective": "Break a simulated enterprise perimeter by chaining web, device, and server intel.",
        "briefing": "A major company target requires full-chain recon and staged exploit simulation.",
        "techniques": ["Recon Fusion", "Credential Audit Simulation", "Service Correlation", "Lateral Planning"],
        "intel_cost": 4500, "intel": "Combine route-token-5x + svc-8443-core + payload.role=club-admin in one key chain.",
        "clues": [{"type": "hint", "content": "Use outputs from katana, nmap, and jwt-tool simulations."}, {"type": "hint", "content": "Credential clue appears in hydra-sim."}],
        "answer": "route-token-5x-svc-8443-core-club-admin-admin-lab2026", "required_tools": ["katana", "nmap", "jwt-tool", "hydra-sim", "masscan-lite"], "required_crew": ["packet-raven", "ghost-daemon", "cipher-sage"], "depends_on": ["m10-legacy-fusion-op"], "reuse": ["m5 + m6 + m10 + credential audit synthesis"],
    },
    "m12-bank-fortress-incident": {
        "mission_type": "company_big_hack",
        "title": "Bank Fortress Incident", "difficulty": 12, "reward": 52000,
        "objective": "Simulate red-team sequence against a bank-grade segmented environment.",
        "briefing": "Hard mode: multi-zone target requiring device hash recovery and privilege correlation.",
        "techniques": ["Segmented Recon", "Hash Recovery Simulation", "Privilege Graphing", "Multi-Stage Exploit Design"],
        "intel_cost": 6200, "intel": "Fuse ops-device-key and pivot-alpha-gamma with role token.",
        "clues": [{"type": "hint", "content": "Use hashcat-sim and socket pivot outputs."}, {"type": "hint", "content": "Final key starts with bank-core."}],
        "answer": "bank-core-ops-device-key-pivot-alpha-gamma-club-admin", "required_tools": ["hashcat-sim", "nmap", "nc", "jwt-tool", "sqlmap", "enum4linux-ng"], "required_crew": ["forensics-owl", "payload-smith", "ghost-daemon"], "depends_on": ["m11-corp-perimeter-collapse", "m7-socket-pivot"], "reuse": ["m7 + m10 + device hash chain"],
    },
    "m13-global-conglomerate-blackout": {
        "mission_type": "company_big_hack",
        "title": "Global Conglomerate Blackout", "difficulty": 13, "reward": 75000,
        "objective": "Complete the ultimate large-target simulation with all mission types integrated.",
        "briefing": "Final struggle mission: every core technique, every mission type, full stack coordination.",
        "techniques": ["Recon", "Scanning", "Exploitation Simulation", "Cross-Domain Correlation", "Operational Strategy"],
        "intel_cost": 9000, "intel": "Final chain: <m2>-<m6>-<m9>-<m12-core>. Keep lowercase and strict order.",
        "clues": [{"type": "hint", "content": "Checkpoint from mission 2 remains essential."}, {"type": "hint", "content": "Bank-core token from mission 12 is the anchor."}],
        "answer": "checkpoint-one-svc-8443-core-checkpoint-one-delta9-bank-core", "required_tools": ["curl", "httpx", "subfinder", "katana", "nmap", "nc", "sqlmap", "ffuf", "jwt-tool", "hydra-sim", "hashcat-sim", "masscan-lite", "enum4linux-ng"], "required_crew": ["script-kid", "packet-raven", "ghost-daemon", "forensics-owl", "payload-smith", "cipher-sage"], "depends_on": ["m12-bank-fortress-incident", "m9-compound-archive-fuzz", "m2-archive-trace"], "reuse": ["all mission tracks merged"],
    },
}

def extend_builtin_missions() -> None:
    # Add many more built-in missions with increasing difficulty and mixed types.
    labels = {
        "website_hack": "Website Hack",
        "personal_device_hack": "Personal Device Hack",
        "server_hack": "Server Hack",
        "company_big_hack": "Company/Big Hack",
    }
    tracks = [
        ("website_hack", "web"),
        ("personal_device_hack", "device"),
        ("server_hack", "server"),
        ("company_big_hack", "corp"),
    ]
    req_tools = {
        "website_hack": ["curl", "httpx", "ffuf"],
        "personal_device_hack": ["hashcat-sim", "enum4linux-ng", "hydra-sim"],
        "server_hack": ["nmap", "masscan-lite", "nc", "sqlmap"],
        "company_big_hack": ["nmap", "httpx", "jwt-tool", "sqlmap", "hydra-sim", "hashcat-sim"],
    }
    req_crew = {
        "website_hack": ["script-kid"],
        "personal_device_hack": ["forensics-owl"],
        "server_hack": ["packet-raven", "ghost-daemon"],
        "company_big_hack": ["payload-smith", "cipher-sage", "ghost-daemon"],
    }
    last = "m13-global-conglomerate-blackout"
    for idx in range(14, 34):
        mtype, slug = tracks[(idx - 14) % len(tracks)]
        mid = f"m{idx}-{slug}-gauntlet"
        MISSIONS[mid] = {
            "mission_type": mtype,
            "title": f"{labels[mtype]} Gauntlet {idx}",
            "difficulty": idx,
            "reward": 80000 + ((idx - 14) * 9000),
            "objective": f"Clear advanced {labels[mtype]} simulation stage {idx}.",
            "briefing": "High-pressure operation with stacked requirements and chained clues.",
            "techniques": ["Recon", "Scanning", "Exploitation Simulation", "Cross-Mission Correlation"],
            "intel_cost": 9500 + ((idx - 14) * 450),
            "intel": "Cross-check prior mission outputs and terminal artifacts before submitting key.",
            "clues": [{"type": "hint", "content": "Combine current mission hints with previous operation traces."}],
            "answer": f"{slug}-stage-{idx}-core",
            "required_tools": req_tools[mtype],
            "required_crew": req_crew[mtype],
            "depends_on": [last],
            "reuse": [f"mission {idx-1} chain reuse", "multi-track synthesis"],
        }
        last = mid


extend_builtin_missions()
MISSION_ORDER = list(MISSIONS.keys())
TERMINAL_COMMANDS = [
    "help", "linux-help", "nmap-help", "ls", "pwd", "whoami", "missions", "tools", "crew", "history", "sudo",
    "b64d", "cat training_notes.md", "nmap", "curl", "nc", "httpx", "subfinder", "katana",
    "sqlmap", "ffuf", "jwt-tool", "hydra-sim", "hashcat-sim", "masscan-lite", "enum4linux-ng", "clear"
]
SIDE_MISSIONS = {
    "sm-recon-sweep": {
        "title": "Recon Sweep",
        "objective": "Run recon on three simulated targets.",
        "reward": 2100,
        "xp": 90,
        "required_tools": ["httpx", "subfinder"],
        "required_crew": [],
        "mission_type": "website_hack",
    },
    "sm-device-cracklab": {
        "title": "Device Crack Lab",
        "objective": "Simulate password recovery against a training device hash set.",
        "reward": 3200,
        "xp": 130,
        "required_tools": ["hashcat-sim"],
        "required_crew": ["forensics-owl"],
        "mission_type": "personal_device_hack",
    },
    "sm-server-hunt": {
        "title": "Server Hunt",
        "objective": "Scan and enumerate an advanced server segment simulation.",
        "reward": 4200,
        "xp": 165,
        "required_tools": ["masscan-lite", "enum4linux-ng"],
        "required_crew": ["packet-raven"],
        "mission_type": "server_hack",
    },
    "sm-corp-ops-prep": {
        "title": "Corporate Ops Prep",
        "objective": "Practice a multi-stage chain to prep for big-company operation.",
        "reward": 7000,
        "xp": 230,
        "required_tools": ["hydra-sim", "jwt-tool", "sqlmap"],
        "required_crew": ["payload-smith", "cipher-sage"],
        "mission_type": "company_big_hack",
    },
}
DAILY_CONTRACTS = [
    {"id": "cmd-drill", "title": "Command Drill", "objective": "Run 5 terminal commands in the training shell.", "metric": "terminal_commands", "target": 5, "reward": 1800},
    {"id": "intel-procurement", "title": "Intel Procurement", "objective": "Purchase intel for any mission.", "metric": "intel_buys", "target": 1, "reward": 2200},
    {"id": "field-operation", "title": "Field Operation", "objective": "Complete one mission today.", "metric": "missions_completed", "target": 1, "reward": 3000},
]


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    db.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        nickname TEXT NOT NULL DEFAULT '',
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL,
        money INTEGER NOT NULL DEFAULT 0,
        reputation INTEGER NOT NULL DEFAULT 0,
        total_earned INTEGER NOT NULL DEFAULT 0,
        total_spent INTEGER NOT NULL DEFAULT 0,
        streak INTEGER NOT NULL DEFAULT 0,
        last_claim_date TEXT,
        is_admin INTEGER NOT NULL DEFAULT 0
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS user_inventory (
        user_id INTEGER NOT NULL,
        item_type TEXT NOT NULL,
        item_id TEXT NOT NULL,
        PRIMARY KEY (user_id, item_type, item_id)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS user_progress (
        user_id INTEGER NOT NULL,
        mission_id TEXT NOT NULL,
        completed_at TEXT NOT NULL,
        PRIMARY KEY (user_id, mission_id)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS user_intel (
        user_id INTEGER NOT NULL,
        mission_id TEXT NOT NULL,
        purchased_at TEXT NOT NULL,
        PRIMARY KEY (user_id, mission_id)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS user_daily (
        user_id INTEGER NOT NULL,
        day TEXT NOT NULL,
        terminal_commands INTEGER NOT NULL DEFAULT 0,
        intel_buys INTEGER NOT NULL DEFAULT 0,
        missions_completed INTEGER NOT NULL DEFAULT 0,
        contract_claimed INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (user_id, day)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS user_side_progress (
        user_id INTEGER NOT NULL,
        side_id TEXT NOT NULL,
        completed_at TEXT NOT NULL,
        PRIMARY KEY (user_id, side_id)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS custom_missions (
        mission_id TEXT PRIMARY KEY,
        mission_json TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        updated_by INTEGER
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS user_activity (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        seen_at TEXT NOT NULL,
        ip_address TEXT,
        user_agent TEXT,
        device_hint TEXT
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS tournaments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        mission_type TEXT,
        mission_id TEXT,
        start_at TEXT NOT NULL,
        end_at TEXT NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_by INTEGER
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS tournament_entries (
        tournament_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        best_seconds INTEGER NOT NULL,
        completed_at TEXT NOT NULL,
        PRIMARY KEY (tournament_id, user_id)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS mission_runtime (
        user_id INTEGER NOT NULL,
        mission_id TEXT NOT NULL,
        started_at TEXT NOT NULL,
        PRIMARY KEY (user_id, mission_id)
    )""")
    db.commit()


def ensure_db_migrations() -> None:
    db = get_db()
    columns = {row["name"] for row in db.execute("PRAGMA table_info(users)").fetchall()}
    if "xp" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN xp INTEGER NOT NULL DEFAULT 0")
    if "level" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN level INTEGER NOT NULL DEFAULT 1")
    if "is_admin" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0")
    if "nickname" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN nickname TEXT NOT NULL DEFAULT ''")
    db.execute("UPDATE users SET nickname = username WHERE nickname = ''")
    db.commit()


def ensure_admin_account() -> None:
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "Admin#2026Secure")
    db = get_db()
    row = db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    if row:
        db.execute(
            """
            UPDATE users
            SET is_admin = 1,
                nickname = CASE WHEN nickname = '' THEN 'Administrator' ELSE nickname END,
                password_hash = ?
            WHERE id = ?
            """,
            (generate_password_hash(password), row["id"]),
        )
    else:
        db.execute(
            "INSERT INTO users (username, nickname, password_hash, created_at, is_admin) VALUES (?, ?, ?, ?, 1)",
            (username, "Administrator", generate_password_hash(password), now_iso()),
        )
    db.commit()


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        user = fetch_user(session["user_id"])
        if not user or not user["is_admin"]:
            flash("Admin access required.", "error")
            return redirect(url_for("home"))
        return fn(*args, **kwargs)
    return wrapper

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login to continue.", "info")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def now_iso() -> str:
    return dt.datetime.utcnow().isoformat(timespec="seconds")


def parse_iso(value: str) -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(value)
    except ValueError:
        return dt.datetime.utcnow()


def today_str() -> str:
    return dt.date.today().isoformat()


def validate_password_strength(password: str) -> str | None:
    if len(password) < 10:
        return "Password must be at least 10 characters."
    if not any(c.islower() for c in password):
        return "Password must include a lowercase letter."
    if not any(c.isupper() for c in password):
        return "Password must include an uppercase letter."
    if not any(c.isdigit() for c in password):
        return "Password must include a number."
    if not any(not c.isalnum() for c in password):
        return "Password must include a symbol."
    return None


def fetch_user(user_id: int):
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def load_custom_missions() -> dict:
    db = get_db()
    out = {}
    for row in db.execute("SELECT mission_id, mission_json FROM custom_missions").fetchall():
        try:
            payload = json.loads(row["mission_json"])
            if isinstance(payload, dict):
                out[row["mission_id"]] = payload
        except json.JSONDecodeError:
            continue
    return out


def refresh_mission_cache() -> None:
    merged = dict(MISSIONS)
    merged.update(load_custom_missions())
    ordered = sorted(merged.items(), key=lambda item: (int(item[1].get("difficulty", 1)), item[0]))
    MISSIONS.clear()
    MISSIONS.update({k: v for k, v in ordered})
    global MISSION_ORDER
    MISSION_ORDER = [k for k, _ in ordered]


def detect_device(user_agent: str) -> str:
    ua = (user_agent or "").lower()
    if "android" in ua or "iphone" in ua or "mobile" in ua:
        return "mobile"
    if "ipad" in ua or "tablet" in ua:
        return "tablet"
    return "desktop"


def log_activity(user_id: int) -> None:
    db = get_db()
    db.execute(
        "INSERT INTO user_activity (user_id, seen_at, ip_address, user_agent, device_hint) VALUES (?, ?, ?, ?, ?)",
        (
            user_id,
            now_iso(),
            request.headers.get("X-Forwarded-For", request.remote_addr),
            request.headers.get("User-Agent", "")[:300],
            detect_device(request.headers.get("User-Agent", "")),
        ),
    )
    db.commit()


def fetch_user_state(user_id: int) -> dict:
    db = get_db()
    tools = [r["item_id"] for r in db.execute("SELECT item_id FROM user_inventory WHERE user_id = ? AND item_type = 'tool' ORDER BY item_id", (user_id,))]
    crew = [r["item_id"] for r in db.execute("SELECT item_id FROM user_inventory WHERE user_id = ? AND item_type = 'crew' ORDER BY item_id", (user_id,))]
    completed = [r["mission_id"] for r in db.execute("SELECT mission_id FROM user_progress WHERE user_id = ? ORDER BY completed_at", (user_id,))]
    intel = [r["mission_id"] for r in db.execute("SELECT mission_id FROM user_intel WHERE user_id = ? ORDER BY purchased_at", (user_id,))]
    side_completed = [r["side_id"] for r in db.execute("SELECT side_id FROM user_side_progress WHERE user_id = ? ORDER BY completed_at", (user_id,))]
    return {"owned_tools": tools, "hired_crew": crew, "completed": completed, "intel_owned": intel, "side_completed": side_completed}


def completion_percent(completed: list[str]) -> int:
    return int((len(completed) / len(MISSIONS)) * 100) if MISSIONS else 0


def gang_rank(reputation: int) -> str:
    if reputation < 10:
        return "Street Node"
    if reputation < 25:
        return "Shadow Cell"
    if reputation < 50:
        return "Phantom Ring"
    if reputation < 90:
        return "Underground Syndicate"
    return "Mythic Core"


def hq_level(tools: list[str], crew: list[str], reputation: int) -> int:
    return 1 + len(crew) + len(tools) // 2 + reputation // 20


def reward_multiplier(tools: list[str], crew: list[str]) -> float:
    return round(1.0 + min(1.5, len(tools) * 0.05 + len(crew) * 0.08), 2)


def type_label(mission_type: str) -> str:
    labels = {
        "website_hack": "Website Hack",
        "personal_device_hack": "Personal Device Hack",
        "server_hack": "Server Hack",
        "company_big_hack": "Company/Big Hack",
    }
    return labels.get(mission_type, mission_type.replace("_", " ").title())


def xp_needed_for_level(level: int) -> int:
    return 120 + ((level - 1) * 80)


def apply_xp(user_id: int, xp_gain: int) -> tuple[int, int]:
    user = fetch_user(user_id)
    xp = user["xp"] + xp_gain
    level = max(1, user["level"])
    while xp >= xp_needed_for_level(level):
        xp -= xp_needed_for_level(level)
        level += 1
    get_db().execute("UPDATE users SET xp = ?, level = ? WHERE id = ?", (xp, level, user_id))
    get_db().commit()
    return xp, level


def mission_gate(mission_id: str, state: dict) -> dict:
    mission = MISSIONS[mission_id]
    owned_tools = set(state["owned_tools"])
    hired_crew = set(state["hired_crew"])
    completed = set(state["completed"])
    missing_tools = [t for t in mission["required_tools"] if t not in owned_tools]
    missing_crew = [c for c in mission["required_crew"] if c not in hired_crew]
    missing_dependencies = [m for m in mission.get("depends_on", []) if m not in completed]
    return {
        "missing_tools": missing_tools,
        "missing_crew": missing_crew,
        "missing_dependencies": missing_dependencies,
        "unlocked": not missing_dependencies,
        "can_attempt": not missing_tools and not missing_crew and not missing_dependencies,
    }


def side_gate(side_id: str, state: dict) -> dict:
    side = SIDE_MISSIONS[side_id]
    owned_tools = set(state["owned_tools"])
    hired_crew = set(state["hired_crew"])
    missing_tools = [t for t in side["required_tools"] if t not in owned_tools]
    missing_crew = [c for c in side["required_crew"] if c not in hired_crew]
    return {
        "missing_tools": missing_tools,
        "missing_crew": missing_crew,
        "can_attempt": not missing_tools and not missing_crew,
    }


def ensure_daily_row(user_id: int, day: str) -> sqlite3.Row:
    db = get_db()
    db.execute("INSERT OR IGNORE INTO user_daily (user_id, day) VALUES (?, ?)", (user_id, day))
    db.commit()
    return db.execute("SELECT * FROM user_daily WHERE user_id = ? AND day = ?", (user_id, day)).fetchone()


def add_daily_metric(user_id: int, metric: str, amount: int = 1) -> None:
    if metric not in {"terminal_commands", "intel_buys", "missions_completed"}:
        return
    day = today_str()
    ensure_daily_row(user_id, day)
    db = get_db()
    db.execute(f"UPDATE user_daily SET {metric} = {metric} + ? WHERE user_id = ? AND day = ?", (amount, user_id, day))
    db.commit()


def todays_contract(user_id: int) -> dict:
    seed = f"{today_str()}:{user_id}"
    rng = random.Random(seed)
    return DAILY_CONTRACTS[rng.randrange(len(DAILY_CONTRACTS))]


def contract_progress(user_id: int) -> dict:
    contract = todays_contract(user_id)
    row = ensure_daily_row(user_id, today_str())
    value = row[contract["metric"]]
    progress = min(value, contract["target"])
    return {
        "contract": contract,
        "value": value,
        "progress": progress,
        "claimed": bool(row["contract_claimed"]),
        "can_claim": value >= contract["target"] and not bool(row["contract_claimed"]),
    }


def start_mission_runtime(user_id: int, mission_id: str) -> None:
    get_db().execute(
        "INSERT OR IGNORE INTO mission_runtime (user_id, mission_id, started_at) VALUES (?, ?, ?)",
        (user_id, mission_id, now_iso()),
    )
    get_db().commit()


def finish_mission_runtime(user_id: int, mission_id: str) -> int:
    db = get_db()
    row = db.execute(
        "SELECT started_at FROM mission_runtime WHERE user_id = ? AND mission_id = ?",
        (user_id, mission_id),
    ).fetchone()
    started = parse_iso(row["started_at"]) if row else (dt.datetime.utcnow() - dt.timedelta(seconds=999))
    seconds = max(1, int((dt.datetime.utcnow() - started).total_seconds()))
    db.execute("DELETE FROM mission_runtime WHERE user_id = ? AND mission_id = ?", (user_id, mission_id))
    db.commit()
    return seconds


def tournament_candidates(mission_id: str, mission_type: str) -> list[sqlite3.Row]:
    now = now_iso()
    return get_db().execute(
        """
        SELECT * FROM tournaments
        WHERE is_active = 1
          AND start_at <= ?
          AND end_at >= ?
          AND (mission_id = ? OR (mission_id IS NULL AND mission_type = ?))
        """,
        (now, now, mission_id, mission_type),
    ).fetchall()


def register_tournament_result(user_id: int, mission_id: str, mission_type: str, seconds: int) -> None:
    db = get_db()
    for t in tournament_candidates(mission_id, mission_type):
        current = db.execute(
            "SELECT best_seconds FROM tournament_entries WHERE tournament_id = ? AND user_id = ?",
            (t["id"], user_id),
        ).fetchone()
        if current is None or seconds < current["best_seconds"]:
            db.execute(
                """
                INSERT INTO tournament_entries (tournament_id, user_id, best_seconds, completed_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(tournament_id, user_id) DO UPDATE SET best_seconds=excluded.best_seconds, completed_at=excluded.completed_at
                """,
                (t["id"], user_id, seconds, now_iso()),
            )
    db.commit()


def build_user_context(user_id: int) -> dict:
    user = fetch_user(user_id)
    state = fetch_user_state(user_id)
    rep = user["reputation"] if user else 0
    type_counts = {}
    for m in MISSIONS.values():
        t = m["mission_type"]
        type_counts[t] = type_counts.get(t, 0) + 1
    return {
        "user": user,
        "missions": MISSIONS,
        "side_missions": SIDE_MISSIONS,
        "mission_order": MISSION_ORDER,
        "mission_types": MISSION_TYPES,
        "tools_store": TOOLS_STORE,
        "crew_store": CREW_STORE,
        "rank": gang_rank(rep),
        "gang_rank": gang_rank(rep),
        "completion": completion_percent(state["completed"]),
        "hq_level": hq_level(state["owned_tools"], state["hired_crew"], rep),
        "multiplier": reward_multiplier(state["owned_tools"], state["hired_crew"]),
        "level": user["level"],
        "xp": user["xp"],
        "xp_needed": xp_needed_for_level(user["level"]),
        "type_counts": type_counts,
        "mission_type_label": type_label,
        **state,
    }


@app.before_request
def load_user() -> None:
    refresh_mission_cache()
    user_id = session.get("user_id")
    g.user = fetch_user(user_id) if user_id else None
    if g.user and request.endpoint != "static":
        log_activity(g.user["id"])


@app.context_processor
def inject_globals() -> dict:
    if not g.user:
        return {"authed": False}
    state = fetch_user_state(g.user["id"])
    rep = g.user["reputation"]
    return {
        "authed": True,
        "current_username": g.user["username"],
        "current_nickname": g.user["nickname"] or g.user["username"],
        "money": g.user["money"],
        "reputation": rep,
        "level": g.user["level"],
        "xp": g.user["xp"],
        "is_admin": bool(g.user["is_admin"]),
        "gang_rank": gang_rank(rep),
        "hq_level": hq_level(state["owned_tools"], state["hired_crew"], rep),
    }


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("home"))
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        nickname = request.form.get("nickname", "").strip()
        password = request.form.get("password", "")
        if username == os.getenv("ADMIN_USERNAME", "admin"):
            flash("This username is reserved.", "error")
            return render_template("register.html")
        if len(username) < 3:
            flash("Username must be at least 3 chars.", "error")
            return render_template("register.html")
        if len(nickname) < 2:
            flash("Nickname must be at least 2 chars.", "error")
            return render_template("register.html")
        pwd_err = validate_password_strength(password)
        if pwd_err:
            flash(pwd_err, "error")
            return render_template("register.html")
        db = get_db()
        exists = db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if exists:
            flash("Username already exists.", "error")
            return render_template("register.html")
        db.execute(
            "INSERT INTO users (username, nickname, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (username, nickname, generate_password_hash(password), now_iso()),
        )
        db.commit()
        flash("Account created. Login now.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = fetch_user(session["user_id"])
    if request.method == "POST":
        action = request.form.get("action", "")
        db = get_db()
        if action == "profile":
            new_username = request.form.get("username", "").strip().lower()
            new_nickname = request.form.get("nickname", "").strip()
            if len(new_username) < 3 or len(new_nickname) < 2:
                flash("Username must be >= 3 and nickname >= 2.", "error")
                return redirect(url_for("profile"))
            if new_username != user["username"]:
                exists = db.execute("SELECT id FROM users WHERE username = ?", (new_username,)).fetchone()
                if exists:
                    flash("Username already taken.", "error")
                    return redirect(url_for("profile"))
            db.execute("UPDATE users SET username = ?, nickname = ? WHERE id = ?", (new_username, new_nickname, user["id"]))
            db.commit()
            flash("Profile updated.", "success")
            return redirect(url_for("profile"))
        if action == "password":
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            if not check_password_hash(user["password_hash"], current_password):
                flash("Current password incorrect.", "error")
                return redirect(url_for("profile"))
            pwd_err = validate_password_strength(new_password)
            if pwd_err:
                flash(pwd_err, "error")
                return redirect(url_for("profile"))
            db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (generate_password_hash(new_password), user["id"]))
            db.commit()
            flash("Password updated.", "success")
            return redirect(url_for("profile"))
    return render_template("profile.html", **build_user_context(session["user_id"]))


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("home"))
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid login credentials.", "error")
            return render_template("login.html")
        session.clear()
        session["user_id"] = user["id"]
        flash("Welcome back.", "success")
        return redirect(url_for("home"))
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("login"))

@app.route("/")
@login_required
def home():
    ctx = build_user_context(session["user_id"])
    ctx["daily_contract"] = contract_progress(session["user_id"])
    return render_template("home.html", **ctx)


@app.route("/missions")
@login_required
def missions():
    ctx = build_user_context(session["user_id"])
    selected_type = request.args.get("type", "all")
    if selected_type not in MISSION_TYPES:
        selected_type = "all"
    ctx["gates"] = {m_id: mission_gate(m_id, ctx) for m_id in MISSION_ORDER}
    ctx["selected_type"] = selected_type
    ctx["mission_types"] = MISSION_TYPES
    if selected_type == "all":
        ctx["visible_mission_order"] = MISSION_ORDER
    else:
        ctx["visible_mission_order"] = [m_id for m_id in MISSION_ORDER if ctx["missions"][m_id].get("mission_type") == selected_type]
    return render_template("missions.html", **ctx)


@app.route("/mission/<mission_id>", methods=["GET", "POST"])
@login_required
def mission(mission_id: str):
    if mission_id not in MISSIONS:
        return "Mission does not exist", 404
    user_id = session["user_id"]
    ctx = build_user_context(user_id)
    mission_data = MISSIONS[mission_id]
    gate = mission_gate(mission_id, ctx)
    solved = mission_id in ctx["completed"]
    intel_bought = mission_id in ctx["intel_owned"]
    error = None
    if request.method == "POST":
        if solved:
            flash("Mission already completed.", "info")
            return redirect(url_for("missions"))
        if not gate["can_attempt"]:
            flash("Mission locked. Complete dependencies and buy missing assets.", "error")
            return redirect(url_for("mission", mission_id=mission_id))
        answer = request.form.get("answer", "").strip()
        if answer == mission_data["answer"]:
            reward = int(mission_data["reward"] * ctx["multiplier"])
            xp_gain = (mission_data["difficulty"] * 45) + (70 if mission_data["mission_type"] == "company_big_hack" else 0)
            runtime_seconds = finish_mission_runtime(user_id, mission_id)
            db = get_db()
            db.execute("INSERT OR IGNORE INTO user_progress (user_id, mission_id, completed_at) VALUES (?, ?, ?)", (user_id, mission_id, now_iso()))
            db.execute("UPDATE users SET money = money + ?, reputation = reputation + ?, total_earned = total_earned + ? WHERE id = ?", (reward, mission_data["difficulty"], reward, user_id))
            db.commit()
            old_level = ctx["level"]
            _xp, new_level = apply_xp(user_id, xp_gain)
            register_tournament_result(user_id, mission_id, mission_data["mission_type"], runtime_seconds)
            add_daily_metric(user_id, "missions_completed")
            flash(f"Mission complete in {runtime_seconds}s. +${reward}, +{xp_gain} XP", "success")
            if new_level > old_level:
                flash(f"Level up. You reached level {new_level}.", "success")
            return redirect(url_for("missions"))
        error = "Invalid mission key. Re-check clues and terminal output."
    elif not solved and gate["can_attempt"]:
        start_mission_runtime(user_id, mission_id)
    ctx.update({
        "mission_id": mission_id,
        "mission": mission_data,
        "gate": gate,
        "solved": solved,
        "intel_bought": intel_bought,
        "projected_reward": int(mission_data["reward"] * ctx["multiplier"]),
        "projected_xp": (mission_data["difficulty"] * 45) + (70 if mission_data["mission_type"] == "company_big_hack" else 0),
        "error": error,
    })
    return render_template("mission.html", **ctx)


@app.route("/market")
@login_required
def market():
    return render_template("market.html", **build_user_context(session["user_id"]))


@app.route("/buy/tool/<tool_id>", methods=["POST"])
@login_required
def buy_tool(tool_id: str):
    if tool_id not in TOOLS_STORE:
        flash("Tool not found.", "error")
        return redirect(url_for("market"))
    user_id = session["user_id"]
    ctx = build_user_context(user_id)
    tool = TOOLS_STORE[tool_id]
    if tool_id in ctx["owned_tools"]:
        flash("Tool already owned.", "info")
        return redirect(url_for("market"))
    if ctx["user"]["money"] < tool["price"]:
        flash("Not enough money.", "error")
        return redirect(url_for("market"))
    db = get_db()
    db.execute("INSERT INTO user_inventory (user_id, item_type, item_id) VALUES (?, 'tool', ?)", (user_id, tool_id))
    db.execute("UPDATE users SET money = money - ?, total_spent = total_spent + ? WHERE id = ?", (tool["price"], tool["price"], user_id))
    db.commit()
    flash(f"Purchased tool: {tool['name']}", "success")
    return redirect(url_for("market"))


@app.route("/crew")
@login_required
def crew():
    return render_template("crew.html", **build_user_context(session["user_id"]))


@app.route("/hire/<crew_id>", methods=["POST"])
@login_required
def hire(crew_id: str):
    if crew_id not in CREW_STORE:
        flash("Crew member not found.", "error")
        return redirect(url_for("crew"))
    user_id = session["user_id"]
    ctx = build_user_context(user_id)
    member = CREW_STORE[crew_id]
    if crew_id in ctx["hired_crew"]:
        flash("Crew member already hired.", "info")
        return redirect(url_for("crew"))
    if ctx["user"]["money"] < member["cost"]:
        flash("Not enough money to hire this member.", "error")
        return redirect(url_for("crew"))
    db = get_db()
    db.execute("INSERT INTO user_inventory (user_id, item_type, item_id) VALUES (?, 'crew', ?)", (user_id, crew_id))
    db.execute("UPDATE users SET money = money - ?, total_spent = total_spent + ? WHERE id = ?", (member["cost"], member["cost"], user_id))
    db.commit()
    flash(f"Hired {member['name']}.", "success")
    return redirect(url_for("crew"))


@app.route("/buy/intel/<mission_id>", methods=["POST"])
@login_required
def buy_intel(mission_id: str):
    if mission_id not in MISSIONS:
        flash("Mission intel not found.", "error")
        return redirect(url_for("missions"))
    user_id = session["user_id"]
    ctx = build_user_context(user_id)
    mission_data = MISSIONS[mission_id]
    if mission_id in ctx["intel_owned"]:
        flash("Intel already purchased for this mission.", "info")
        return redirect(url_for("mission", mission_id=mission_id))
    if ctx["user"]["money"] < mission_data["intel_cost"]:
        flash("Not enough money for intel.", "error")
        return redirect(url_for("mission", mission_id=mission_id))
    db = get_db()
    db.execute("INSERT INTO user_intel (user_id, mission_id, purchased_at) VALUES (?, ?, ?)", (user_id, mission_id, now_iso()))
    db.execute("UPDATE users SET money = money - ?, total_spent = total_spent + ? WHERE id = ?", (mission_data["intel_cost"], mission_data["intel_cost"], user_id))
    db.commit()
    add_daily_metric(user_id, "intel_buys")
    flash("Intel purchased.", "success")
    return redirect(url_for("mission", mission_id=mission_id))


@app.route("/contracts")
@login_required
def contracts():
    ctx = build_user_context(session["user_id"])
    ctx.update(contract_progress(session["user_id"]))
    return render_template("contracts.html", **ctx)


@app.route("/contracts/claim", methods=["POST"])
@login_required
def claim_contract():
    user_id = session["user_id"]
    daily = contract_progress(user_id)
    if not daily["can_claim"]:
        flash("Contract not ready for claim.", "error")
        return redirect(url_for("contracts"))
    today = today_str()
    db = get_db()
    db.execute("UPDATE user_daily SET contract_claimed = 1 WHERE user_id = ? AND day = ?", (user_id, today))
    user = fetch_user(user_id)
    last_claim = user["last_claim_date"]
    streak = user["streak"]
    yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    if last_claim == yesterday:
        streak += 1
    elif last_claim != today:
        streak = 1
    streak_bonus = min(5000, streak * 200)
    total_reward = daily["contract"]["reward"] + streak_bonus
    db.execute("UPDATE users SET money = money + ?, total_earned = total_earned + ?, streak = ?, last_claim_date = ? WHERE id = ?", (total_reward, total_reward, streak, today, user_id))
    db.commit()
    apply_xp(user_id, 30)
    flash(f"Contract claimed. +${total_reward} (streak bonus +${streak_bonus})", "success")
    return redirect(url_for("contracts"))


@app.route("/tournaments")
@login_required
def tournaments():
    now = now_iso()
    rows = get_db().execute(
        "SELECT * FROM tournaments WHERE is_active = 1 AND start_at <= ? AND end_at >= ? ORDER BY end_at ASC",
        (now, now),
    ).fetchall()
    boards = []
    for t in rows:
        entries = get_db().execute(
            """
            SELECT te.best_seconds, te.completed_at, u.username, u.nickname
            FROM tournament_entries te
            JOIN users u ON u.id = te.user_id
            WHERE te.tournament_id = ? AND u.is_admin = 0
            ORDER BY te.best_seconds ASC, te.completed_at ASC
            LIMIT 20
            """,
            (t["id"],),
        ).fetchall()
        boards.append({"t": t, "entries": entries})
    return render_template("tournaments.html", boards=boards, **build_user_context(session["user_id"]))


@app.route("/side-missions")
@login_required
def side_missions():
    ctx = build_user_context(session["user_id"])
    ctx["side_gates"] = {s_id: side_gate(s_id, ctx) for s_id in SIDE_MISSIONS}
    return render_template("side_missions.html", **ctx)


@app.route("/side-mission/<side_id>/complete", methods=["POST"])
@login_required
def complete_side_mission(side_id: str):
    if side_id not in SIDE_MISSIONS:
        flash("Side mission not found.", "error")
        return redirect(url_for("side_missions"))

    user_id = session["user_id"]
    ctx = build_user_context(user_id)
    side = SIDE_MISSIONS[side_id]
    gate = side_gate(side_id, ctx)
    if side_id in ctx["side_completed"]:
        flash("Side mission already completed.", "info")
        return redirect(url_for("side_missions"))
    if not gate["can_attempt"]:
        flash("Missing required tools/crew for this side mission.", "error")
        return redirect(url_for("side_missions"))

    db = get_db()
    db.execute("INSERT INTO user_side_progress (user_id, side_id, completed_at) VALUES (?, ?, ?)", (user_id, side_id, now_iso()))
    db.execute(
        "UPDATE users SET money = money + ?, total_earned = total_earned + ?, reputation = reputation + ? WHERE id = ?",
        (side["reward"], side["reward"], max(1, side["xp"] // 70), user_id),
    )
    db.commit()
    old_level = ctx["level"]
    _xp, new_level = apply_xp(user_id, side["xp"])
    add_daily_metric(user_id, "missions_completed")
    flash(f"Side mission complete. +${side['reward']}, +{side['xp']} XP", "success")
    if new_level > old_level:
        flash(f"Level up. You reached level {new_level}.", "success")
    return redirect(url_for("side_missions"))


def parse_csv(raw: str) -> list[str]:
    return [x.strip() for x in (raw or "").split(",") if x.strip()]


def normalize_mission_payload(payload: dict) -> dict:
    mission_type = payload.get("mission_type", "website_hack")
    if mission_type not in MISSION_TYPES:
        mission_type = "website_hack"
    return {
        "mission_type": mission_type,
        "title": payload.get("title", "Untitled Mission"),
        "difficulty": int(payload.get("difficulty", 1)),
        "reward": int(payload.get("reward", 1000)),
        "objective": payload.get("objective", ""),
        "briefing": payload.get("briefing", ""),
        "techniques": payload.get("techniques", []),
        "intel_cost": int(payload.get("intel_cost", 500)),
        "intel": payload.get("intel", ""),
        "clues": payload.get("clues", []),
        "answer": payload.get("answer", ""),
        "required_tools": payload.get("required_tools", []),
        "required_crew": payload.get("required_crew", []),
        "depends_on": payload.get("depends_on", []),
        "reuse": payload.get("reuse", []),
    }


@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()
    q_user = request.args.get("q_user", "").strip()
    q_ip = request.args.get("q_ip", "").strip()
    q_device = request.args.get("q_device", "").strip()
    like_user = f"%{q_user}%"
    like_ip = f"%{q_ip}%"

    users = db.execute(
        """
        SELECT u.id, u.username, u.nickname, u.money, u.reputation, u.level, u.xp,
               (SELECT COUNT(*) FROM user_progress p WHERE p.user_id = u.id) AS mission_count,
               (SELECT COUNT(*) FROM user_side_progress s WHERE s.user_id = u.id) AS side_count
        FROM users u
        WHERE u.is_admin = 0
          AND (u.username LIKE ? OR u.nickname LIKE ?)
        ORDER BY u.reputation DESC, u.money DESC
        """,
        (like_user, like_user),
    ).fetchall()

    device_clause = ""
    params = [like_user, like_ip]
    if q_device in {"desktop", "mobile", "tablet"}:
        device_clause = " AND ua.device_hint = ? "
        params.append(q_device)

    activity = db.execute(
        f"""
        SELECT ua.user_id, u.username, ua.seen_at, ua.ip_address, ua.device_hint, ua.user_agent
        FROM user_activity ua
        JOIN users u ON u.id = ua.user_id
        WHERE u.is_admin = 0
          AND u.username LIKE ?
          AND COALESCE(ua.ip_address, '') LIKE ?
          {device_clause}
        ORDER BY ua.id DESC
        LIMIT 120
        """,
        tuple(params),
    ).fetchall()
    return render_template(
        "admin_dashboard.html",
        users=users,
        activity=activity,
        missions=MISSIONS,
        q_user=q_user,
        q_ip=q_ip,
        q_device=q_device,
    )


@app.route("/admin/missions", methods=["GET", "POST"])
@admin_required
def admin_missions():
    if request.method == "POST":
        mission_id = request.form.get("mission_id", "").strip()
        if not mission_id:
            flash("Mission ID is required.", "error")
            return redirect(url_for("admin_missions"))
        payload = normalize_mission_payload(
            {
                "mission_type": request.form.get("mission_type", "website_hack"),
                "title": request.form.get("title", ""),
                "difficulty": request.form.get("difficulty", "1"),
                "reward": request.form.get("reward", "1000"),
                "objective": request.form.get("objective", ""),
                "briefing": request.form.get("briefing", ""),
                "techniques": parse_csv(request.form.get("techniques", "")),
                "intel_cost": request.form.get("intel_cost", "500"),
                "intel": request.form.get("intel", ""),
                "clues": [{"type": "hint", "content": request.form.get("clue_hint", "")}],
                "answer": request.form.get("answer", ""),
                "required_tools": parse_csv(request.form.get("required_tools", "")),
                "required_crew": parse_csv(request.form.get("required_crew", "")),
                "depends_on": parse_csv(request.form.get("depends_on", "")),
                "reuse": parse_csv(request.form.get("reuse", "")),
            }
        )
        db = get_db()
        db.execute(
            """
            INSERT INTO custom_missions (mission_id, mission_json, updated_at, updated_by)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(mission_id) DO UPDATE SET mission_json=excluded.mission_json, updated_at=excluded.updated_at, updated_by=excluded.updated_by
            """,
            (mission_id, json.dumps(payload), now_iso(), session["user_id"]),
        )
        db.commit()
        refresh_mission_cache()
        flash("Mission saved.", "success")
        return redirect(url_for("admin_missions"))

    rows = get_db().execute("SELECT mission_id, updated_at, updated_by FROM custom_missions ORDER BY updated_at DESC").fetchall()
    return render_template("admin_missions.html", custom_rows=rows, mission_types=MISSION_TYPES, tools=TOOLS_STORE, crew=CREW_STORE)


@app.route("/admin/tournaments", methods=["GET", "POST"])
@admin_required
def admin_tournaments():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        mission_type = request.form.get("mission_type", "").strip()
        mission_id = request.form.get("mission_id", "").strip()
        end_hours = int(request.form.get("end_hours", "24"))
        if not title:
            flash("Tournament title is required.", "error")
            return redirect(url_for("admin_tournaments"))
        if mission_type not in MISSION_TYPES:
            mission_type = None
        if mission_id and mission_id not in MISSIONS:
            flash("Mission ID does not exist.", "error")
            return redirect(url_for("admin_tournaments"))
        start = dt.datetime.utcnow()
        end = start + dt.timedelta(hours=max(1, min(168, end_hours)))
        get_db().execute(
            """
            INSERT INTO tournaments (title, mission_type, mission_id, start_at, end_at, is_active, created_by)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            """,
            (title, mission_type, mission_id or None, start.isoformat(timespec="seconds"), end.isoformat(timespec="seconds"), session["user_id"]),
        )
        get_db().commit()
        flash("Tournament created.", "success")
        return redirect(url_for("admin_tournaments"))

    rows = get_db().execute("SELECT * FROM tournaments ORDER BY id DESC LIMIT 120").fetchall()
    return render_template("admin_tournaments.html", rows=rows, mission_types=MISSION_TYPES, mission_ids=MISSION_ORDER)

@app.route("/terminal")
@login_required
def terminal():
    ctx = build_user_context(session["user_id"])
    ctx["terminal_commands"] = TERMINAL_COMMANDS
    return render_template("terminal.html", **ctx)


def simulate_terminal(command: str, owned_tools: set[str], state: dict) -> dict:
    cmd = command.strip()
    if not cmd:
        return {"lines": [], "status": "ok"}
    parts = cmd.split()
    base = parts[0].lower()

    def pkt(lines: list[str], status: str = "ok", effect: str = "plain", progress_label: str = "") -> dict:
        return {"lines": lines, "status": status, "effect": effect, "progress_label": progress_label}

    common = {
        "help": "Commands: help, ls, pwd, whoami, missions, tools, crew, clear, linux-help, nmap-help, b64d <text>",
        "linux-help": "Linux basics: ls, pwd, cat <file>, grep <pattern> <file>, history, clear. Use tab for completion.",
        "nmap-help": "Nmap basics (sim): nmap -sV lab.target.local | use -p for specific ports.",
        "ls": "missions.txt  tools.txt  crew.txt  training_notes.md",
        "pwd": "/home/player/underground-club",
        "whoami": "operator",
        "missions": f"Completed {len(state['completed'])}/{len(MISSIONS)} missions.",
        "tools": "Owned tools: " + (", ".join(state["owned_tools"]) or "none"),
        "crew": "Hired crew: " + (", ".join(state["hired_crew"]) or "none"),
        "history": "Use Up/Down arrows to browse local terminal history.",
        "cat training_notes.md": "Safe simulation only. Use legal CTF/labs for real practice.",
    }
    if cmd in common:
        return pkt([common[cmd]])
    if base == "b64d":
        if len(parts) < 2:
            return pkt(["Usage: b64d <base64_text>"], status="error")
        raw = " ".join(parts[1:])
        try:
            decoded = base64.b64decode(raw.encode("utf-8"), validate=True).decode("utf-8")
            return pkt([f"Decoded: {decoded}"], status="success")
        except (binascii.Error, UnicodeDecodeError):
            return pkt(["Invalid Base64 input."], status="error")
    if base == "nmap":
        if "nmap" not in owned_tools:
            return pkt(["nmap: command not found (buy nmap in Market)."], status="error")
        return pkt(["Starting Nmap (simulation)...", "8443/tcp open tls-lab", "8080/tcp open api-lab"], effect="progress", progress_label="Scanning network")
    if base == "nc":
        if "nc" not in owned_tools:
            return pkt(["nc: command not found (buy nc in Market)."], status="error")
        return pkt(["nc simulation connected.", "banner: node-alpha"], effect="progress", progress_label="Opening socket")
    if base == "curl":
        if "curl" not in owned_tools:
            return pkt(["curl: command not found (buy curl in Market)."], status="error")
        return pkt(["HTTP/1.1 200 OK", "X-Lab-Key: hdr-lab-909"], effect="typing")
    if base == "httpx":
        if "httpx" not in owned_tools:
            return pkt(["httpx: command not found (buy httpx in Market)."], status="error")
        return pkt(["lab-app.internal [200] [x-powered-by: lab-engine]"], effect="progress", progress_label="Probing hosts")
    if base == "subfinder":
        if "subfinder" not in owned_tools:
            return pkt(["subfinder: command not found (buy subfinder in Market)."], status="error")
        return pkt(["api.lab.local", "ops-gateway.lab.local", "cdn.lab.local"], effect="typing")
    if base == "katana":
        if "katana" not in owned_tools:
            return pkt(["katana: command not found (buy katana in Market)."], status="error")
        return pkt(["/login", "/dashboard", "/api/internal/dev-notes?token=route-token-5x"], effect="progress", progress_label="Crawling routes")
    if base == "sqlmap":
        if "sqlmap" not in owned_tools:
            return pkt(["sqlmap: command not found (buy sqlmap in Market)."], status="error")
        return pkt(["sqlmap simulation report: injectable parameter found in sandbox target."], effect="progress", progress_label="Testing injection patterns")
    if base == "ffuf":
        if "ffuf" not in owned_tools:
            return pkt(["ffuf: command not found (buy ffuf in Market)."], status="error")
        return pkt(["ffuf simulation:", "/admin-backup [200]", "/ops/hidden-delta9 [200] path-tag=delta9"], effect="progress", progress_label="Fuzzing endpoints")
    if base == "jwt-tool":
        if "jwt-tool" not in owned_tools:
            return pkt(["jwt-tool: command not found (buy jwt-tool in Market)."], status="error")
        return pkt(["jwt-tool simulation decode:", "header.alg=HS256", "payload.role=club-admin"], effect="typing")
    if base == "hydra-sim":
        if "hydra-sim" not in owned_tools:
            return pkt(["hydra-sim: command not found (buy hydra-sim in Market)."], status="error")
        return pkt(["hydra-sim training run:", "credential pattern accepted: admin:lab2026"], effect="progress", progress_label="Auditing credential resilience")
    if base == "hashcat-sim":
        if "hashcat-sim" not in owned_tools:
            return pkt(["hashcat-sim: command not found (buy hashcat-sim in Market)."], status="error")
        return pkt(["hashcat-sim training:", "Recovered hash candidate: ops-device-key"], effect="progress", progress_label="Recovering simulated hashes")
    if base == "masscan-lite":
        if "masscan-lite" not in owned_tools:
            return pkt(["masscan-lite: command not found (buy masscan-lite in Market)."], status="error")
        return pkt(["masscan-lite simulation:", "10.10.1.8:443 open", "10.10.1.8:8443 open"], effect="progress", progress_label="High-speed scanning")
    if base == "enum4linux-ng":
        if "enum4linux-ng" not in owned_tools:
            return pkt(["enum4linux-ng: command not found (buy enum4linux-ng in Market)."], status="error")
        return pkt(["enum4linux-ng simulation:", "users: svc-backup, audit-bot, dev-admin"], effect="typing")
    if base == "clear":
        return pkt([], effect="clear")
    if base == "sudo":
        return pkt(["sudo: permission denied in training sandbox."], status="error")
    return pkt(["Unknown command. Use 'help'."], status="error")


@app.route("/api/terminal", methods=["POST"])
@login_required
def api_terminal():
    user_id = session["user_id"]
    state = fetch_user_state(user_id)
    data = request.get_json(silent=True) or {}
    command = str(data.get("command", ""))
    packet = simulate_terminal(command, set(state["owned_tools"]), state)
    if command.strip():
        add_daily_metric(user_id, "terminal_commands")
    return jsonify(packet)


@app.route("/objectives")
@login_required
def objectives():
    ctx = build_user_context(session["user_id"])
    ctx["gates"] = {m_id: mission_gate(m_id, ctx) for m_id in MISSION_ORDER}
    ctx["dependency_graph"] = [{"id": m_id, "title": MISSIONS[m_id]["title"], "depends_on": MISSIONS[m_id].get("depends_on", []), "reuse": MISSIONS[m_id].get("reuse", [])} for m_id in MISSION_ORDER]
    return render_template("objectives.html", **ctx)


@app.route("/rewards")
@login_required
def rewards():
    ctx = build_user_context(session["user_id"])
    ctx["top5"] = get_db().execute("SELECT username, nickname, reputation, money FROM users WHERE is_admin = 0 ORDER BY reputation DESC, money DESC LIMIT 5").fetchall()
    return render_template("rewards.html", **ctx)


@app.route("/leaderboard")
@login_required
def leaderboard():
    rows = get_db().execute("SELECT username, nickname, reputation, money, total_earned FROM users WHERE is_admin = 0 ORDER BY reputation DESC, money DESC LIMIT 50").fetchall()
    return render_template("leaderboard.html", rows=rows, **build_user_context(session["user_id"]))


@app.route("/lab/archive-7")
def archive_lab():
    return """
    <h3>Archive Node 7</h3>
    <p>Status: legacy training snapshot</p>
    <p>Encoded checkpoint: Y2hlY2twb2ludC1vbmU=</p>
    <p>Reminder: This lab is for defensive training in isolated environments only.</p>
    """


@app.route("/api/status")
@login_required
def api_status():
    ctx = build_user_context(session["user_id"])
    return jsonify({
        "money": ctx["user"]["money"],
        "completed": len(ctx["completed"]),
        "total": len(MISSIONS),
        "progress": ctx["completion"],
        "reputation": ctx["user"]["reputation"],
        "rank": ctx["rank"],
        "hq_level": ctx["hq_level"],
        "level": ctx["level"],
        "xp": ctx["xp"],
        "xp_needed": ctx["xp_needed"],
    })


@app.route("/reset", methods=["POST"])
@login_required
def reset():
    user_id = session["user_id"]
    db = get_db()
    db.execute("DELETE FROM user_inventory WHERE user_id = ?", (user_id,))
    db.execute("DELETE FROM user_progress WHERE user_id = ?", (user_id,))
    db.execute("DELETE FROM user_intel WHERE user_id = ?", (user_id,))
    db.execute("DELETE FROM user_daily WHERE user_id = ?", (user_id,))
    db.execute("DELETE FROM user_side_progress WHERE user_id = ?", (user_id,))
    db.execute("UPDATE users SET money = 0, reputation = 0, total_earned = 0, total_spent = 0, streak = 0, last_claim_date = NULL, xp = 0, level = 1 WHERE id = ?", (user_id,))
    db.commit()
    flash("Campaign reset.", "info")
    return redirect(url_for("home"))


with app.app_context():
    init_db()
    ensure_db_migrations()
    ensure_admin_account()
    refresh_mission_cache()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))  # dynamic port for Render
    app.run(host="0.0.0.0", port=port)


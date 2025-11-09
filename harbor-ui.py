from flask import Flask, render_template, request, session
import os
import sys
import signal
import time
import json
import random
import threading
import concurrent.futures
import requests
import urllib3
from config import config


# --------------------------------------------------------------------------------------------------------------------------------- #
# Flask Application Setup
# --------------------------------------------------------------------------------------------------------------------------------- #

cache_timer = None
app = Flask(__name__)
app.secret_key = "harbor-ui_secret"
app.config.from_object(config)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

CACHE_FILE = "data/harbor_cache.json"
lock = threading.Lock()

# --------------------------------------------------------------------------------------------------------------------------------- #
# Harbor API Section
# --------------------------------------------------------------------------------------------------------------------------------- #
def harbor_get(endpoint: str):
    url = f"{config.HARBOR_URL}{config.HARBOR_API_VERSION}{endpoint}"
    try:
        resp = requests.get(
            url,
            auth=(config.HARBOR_USER, config.HARBOR_PASSWORD),
            verify=config.SSL_VERIFY,
            timeout=10
        )
        if resp.status_code == 200:
            return resp.json()
        else:
            app.logger.error(f"Error {resp.status_code} on {endpoint}")
            return None
    except requests.RequestException as e:
        app.logger.error(f"Request failed for {endpoint}: {e}")
        return None

def refresh_cache():
    print("[CacheJob] Updating cache from Harbor ...")
    data = []
    projects = harbor_get(f"/projects?page=1&page_size={config.PAGE_SIZE}") or []

    projects = [
        p for p in projects
        if (p.get("is_public") or p.get("metadata", {}).get("public") == "true")
    ]

    for p in projects:
        pname = p["name"]
        pid = p.get("project_id") or p.get("id")
        is_public = p.get("is_public") or p.get("metadata", {}).get("public") == "true"

        repos = harbor_get(f"/projects/{pname}/repositories?page=1&page_size={config.PAGE_SIZE}") or []

        for r in repos:
            rname = r["name"]
            pull_count = r.get("pull_count", 0)
            artifact_count = r.get("artifact_count", 0)

            artifacts = harbor_get(
                f"/projects/{pname}/repositories/{rname.split('/')[-1]}/artifacts?page_size={config.PAGE_SIZE}"
            ) or []

            tags = []
            for art in artifacts:
                for tag in art.get("tags", []):
                    tags.append(tag["name"])

            data.append({
                "project": pname,
                "project_id": pid,
                "public": is_public,
                "repo": rname,
                "pull_count": pull_count,
                "artifact_count": artifact_count,
                "tags": tags
            })

    os.makedirs("data", exist_ok=True)
    with lock:
        with open(CACHE_FILE, "w") as f:
            json.dump(data, f, indent=2)

    print(f"[CacheJob] Cache updated with {len(data)} repos. [{time.strftime('%H:%M:%S')}]")
    threading.Timer(config.CACHE_INTERVAL, refresh_cache).start()

# --------------------------------------------------------------------------------------------------------------------------------- #
# Routes Section and function
# --------------------------------------------------------------------------------------------------------------------------------- #
@app.route("/")
def index():
    images = ["harbor.jpeg"]

    prev_image = session.get("last_image")
    available_images = [img for img in images if img != prev_image] or images
    selected_image = random.choice(available_images)

    session["last_image"] = selected_image
    return render_template("landing.html", image_filename=selected_image, harbor_url=config.HARBOR_URL)

@app.route("/dashboard")
def dashboard():
    display_url = config.HARBOR_URL.replace("https://", "").replace("http://", "")
    try:
        with lock:
            with open("data/harbor_cache.json") as f:
                cache_data = json.load(f)
    except Exception:
        return render_template("dashboard.html", error="Cache file not found or invalid", projects=[], harbor_host=display_url)

    projects_dict = {}
    for item in cache_data:
        pname = item["project"]
        projects_dict[pname] = {
            "name": pname,
            "id": item.get("project_id", ""),
            "public": item.get("public", "")
        }

    projects = list(projects_dict.values())
    return render_template("dashboard.html", projects=projects, harbor_host=display_url)

@app.route("/dashboard/project/<name>")
def project_detail(name: str):
    display_url = config.HARBOR_URL.replace("https://", "").replace("http://", "")
    try:
        with lock:
            with open("data/harbor_cache.json") as f:
                cache_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return render_template(
            "project_detail.html",
            error="Cache file missing or corrupted. Please wait until cache refreshes.",
            project_name=name,
            repos=[]
        )

    repos = [r for r in cache_data if r["project"] == name]

    for repo in repos:
        repo.setdefault("pull_count", 0)
        repo.setdefault("artifact_count", len(repo.get("tags", [])))

    return render_template(
        "project_detail.html",
        project_name=name,
        repos=repos,
        harbor_host=display_url
    )

@app.route("/dashboard/search")
def search():
    query = (request.args.get("q") or "").strip().lower()
    display_url = config.HARBOR_URL.replace("https://", "").replace("http://", "")
    if not query:
        return render_template("dashboard.html", error="Please enter a search query", harbor_host=display_url)

    # Load cache file
    try:
        with lock:
            with open("data/harbor_cache.json") as f:
                cache_data = json.load(f)
    except FileNotFoundError:
        return render_template("dashboard.html", error="Cache not built yet. Please wait.", harbor_host=display_url)

    # Filter matches
    matched = []
    for entry in cache_data:
        repo_match = query in entry["repo"].lower()
        tag_match = any(query in t.lower() for t in entry["tags"])
        if repo_match or tag_match:
            matched.append(entry)

    # populate defaults for safe rendering
    for repo in matched:
        repo.setdefault("pull_count", 0)
        repo.setdefault("artifact_count", len(repo.get("tags", [])))

    print(f"[Search] '{query}' → {len(matched)} matches")

    # Render same template as project_detail but with custom header
    return render_template(
        "project_detail.html",
        project_name=f"Search results for '{query}'",
        repos=matched,
        harbor_host=display_url
    )

def start_cache_job():
    global cache_timer
    cache_timer = threading.Timer(config.CACHE_INTERVAL, refresh_cache)
    cache_timer.daemon = True
    cache_timer.start()

def graceful_shutdown(signum=None, frame=None):
    print("\n[Shutdown] Terminating Harbor‑UI ...")
    try:
        if cache_timer and cache_timer.is_alive():
            cache_timer.cancel()
            print("[Shutdown] Cache job stopped.")
    except Exception as e:
        print(f"[Shutdown] Error stopping cache job: {e}")

    os._exit(0)

# --------------------------------------------------------------------------------------------------------------------------------- #
# Run Section
# --------------------------------------------------------------------------------------------------------------------------------- #

if __name__ == "__main__":
    # Register signal handlers for single Ctrl+C or docker stop
    signal.signal(signal.SIGINT, graceful_shutdown)
    signal.signal(signal.SIGTERM, graceful_shutdown)

    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        print("[Startup] Harbor‑UI starting cache refresh job ...")
        cache_timer = threading.Timer(5, refresh_cache)
        cache_timer.daemon = True
        cache_timer.start()

    # Run Flask server
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
# Harbor‑UI

<img src="harbor-ui_pic1.png" width="600">

A lightweight Flask‑based front‑end for **Harbor container registry** projects — providing a minimal dashboard to browse **public repositories**, cached locally for fast loading.

---

## Overview
**Harbor‑UI** connects to a Harbor instance via its REST API (`/api/v2.0`) and aggregates public project data such as repositories, tags, and pull counts. The data is periodically refreshed and stored in a local JSON cache (`data/harbor_cache.json`).

<img src="harbor-ui_pic2.png" width="600">

---

## Project Structure
```
/opt/harbor-ui/
├── config.py             # Global configuration and environment variables
├── harbor-ui.py          # Flask application entry point
├── harbor-ui.service     # Systemd unit for background execution
├── harbor-ui.sh          # Installer and bootstrap script (Ubuntu 24.04+)
└── data/harbor_cache.json  # Auto-generated local cache file
```

---

## Configuration (`config.py`)
Configuration values are read from environment variables or default to built‑in presets.

| Variable | Default | Description |
|-----------|----------|-------------|
| `HARBOR_URL` | `https://registry.homayouni.info` | Base Harbor instance URL |
| `HARBOR_USER` | `admin` | Harbor username or robot account |
| `HARBOR_PASSWORD` | `1234` | Corresponding password |
| `HARBOR_API_VERSION` | `/api/v2.0` | API base path |
| `PAGE_SIZE` | `100` | Max page size per API call |
| `SSL_VERIFY` | `false` | Disable if using self‑signed certs |
| `CACHE_INTERVAL` | `300` | Cache refresh interval (seconds) |
| `FLASK_HOST` | `0.0.0.0` | Web server bind address |
| `FLASK_PORT` | `5000` | Listener port |

---

## Installation (Ubuntu 24.04 “Noble”)
Run the provided installation script:

```bash
cd /opt/
git clone https://gitlab.homayouni.info/homayouni/harbor-ui
cd harbor-ui/
bash harbor-ui.sh
```

The script performs:
- Directory validation (`/opt/harbor-ui`)
- Root privilege verification using `check-root-privilege`
- Ubuntu version check (supports noble, jammy, focal)
- Package installation (`python3-flask`, `python3-requests`, `python3-flask-caching`)
- Systemd service setup and enablement

After installation:

```bash
systemctl status harbor-ui.service
```

Access the dashboard at: [http://0.0.0.0:5000](http://0.0.0.0:5000)

---

## Caching and Refresh Logic
Harbor‑UI continuously updates its cache via a background thread (`refresh_cache`). The cache refreshes every `CACHE_INTERVAL` seconds.

The cache file structure resembles:
```json
[
  {
    "project": "library",
    "project_id": 1,
    "public": true,
    "repo": "library/nginx",
    "pull_count": 312,
    "artifact_count": 5,
    "tags": ["latest", "1.25", "1.26"]
  }
]
```

---

## Systemd Service (`harbor-ui.service`)
```ini
[Unit]
Description=Harbor-UI - A frontend for public Harbor container registry projects
After=network.target

[Service]
Type=simple
User=root
Group=root
WorkingDirectory=/opt/harbor-ui
ExecStart=/usr/bin/python3 /opt/harbor-ui/harbor-ui.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Service management commands:
```bash
sudo systemctl start harbor-ui.service
sudo systemctl stop harbor-ui.service
sudo systemctl restart harbor-ui.service
sudo systemctl status harbor-ui.service
```

---

## Web Routes
| Route | Description |
|--------|-------------|
| `/` | Landing page with Harbor login link |
| `/dashboard` | Displays all public Harbor projects |
| `/dashboard/project/<name>` | Shows project repositories, pull counts, and tags |
| `/dashboard/search?q=<term>` | Filters cache contents by tag or repo name |

Templates use Jinja logic to hide the top navigation bar on the **Landing Page**.

---

## Usage Example
When the service is active:
```bash
http://<server-ip>:5000/dashboard
```
You can view:
- List of all public projects
- Search for tags or repositories
- View aggregated pull/download statistics

---

## License

The Hand Project is licensed under the GNU General Public License v3.0 (GPL‑3.0).

You are free to use, modify, and distribute this software, provided that:
- All redistributions must include the same license and attribution.
- Any derivative work must be released under GPL‑3.0 as well.
- There is no warranty; this software is provided “as is”.

For full license terms, see: [https://www.gnu.org/licenses/gpl-3.0.txt](https://www.gnu.org/licenses/gpl-3.0.txt)

---

## Author Notes
This script is part of the **Homayouni.info Infrastructure Toolkit**, a collection of deployment and observability automation utilities designed for reliability and minimal user intervention.

**Please note that this is a personal project, and before deploying it in a production environment, you should review the systemd service file and reconsider the way the Python Flask application is executed.**

---

## Credits
- **Solution design & algorithms** – *Iman Homayouni*  
- **Documentation** – *ChatGPT (OpenAI)*  
© 2025 Homayouni.info


# Doc Scanner save server (for the Mac Mini)

A small Python service in Docker. The scanner app sends it each finished PDF, and it writes the file into a folder in the Mini's iCloud Drive. It only accepts PDFs, only writes inside that one folder, and needs a password.

## Install on the Mini (about 10 minutes)

1. **Make the iCloud folder.** In Finder, open iCloud Drive and create a folder called `Scans`. Add any subfolders you want to file into, for example `Bills`, `Medical`, `Taxes/2026`. The app shows these folders and Claude picks from them. You can add more any time.
   In Finder, right-click `Scans` and choose **Keep Downloaded** so the folder always stays on the Mini.

2. **Copy this `server` folder to the Mini**, next to your other Docker apps, for example `~/docker/doc-scanner-save`.

3. **Settings.** In that folder, in Terminal:
   ```sh
   cp .env.example .env
   open -e .env
   ```
   Change `SCAN_TOKEN` to a long password. Check `ICLOUD_SCANS` points at the folder from step 1. The part after `/Users/` must be your Mac username exactly (`whoami` shows it, e.g. `chriscraft`). Save.

4. **Start it:**
   ```sh
   docker compose up -d --build
   curl http://127.0.0.1:8788/health      # should print {"ok": true, "root_ok": true}
   ```
   It runs as its own Compose project called `doc-scanner`, so it doesn't touch the golf sync container. If you ever see a warning about "orphan containers (castle-high-sync)", ignore it and **don't** use `--remove-orphans`.
   If you get `mkdir /host_mnt/Users/...: permission denied`, the username in `ICLOUD_SCANS` is wrong; fix it in `.env` and run the `up` line again.
   If `root_ok` is `false`, Docker can't see the iCloud folder: open **System Settings › Privacy & Security › Full Disk Access**, turn on **Docker**, restart Docker Desktop and run the `docker compose up -d` line again.

5. **Publish it on your tailnet** under `/scan`, alongside `/golf`:
   ```sh
   tailscale serve status
   tailscale serve --bg --set-path /scan http://127.0.0.1:8788
   ```
   (If `tailscale` isn't found, use `/Applications/Tailscale.app/Contents/MacOS/Tailscale` in its place.) The address is your Mini's name plus `/scan`, like `https://sloth.your-tailnet.ts.net/scan`.

6. **Check from your phone** (Tailscale on): open `https://sloth.your-tailnet.ts.net/scan/health` in Safari. You should see `{"ok": true, "root_ok": true}`.

7. **Connect the app** on each phone: Settings › **Save to iCloud with your Mac Mini**, paste the address (ending in `/scan`) and the password, tap **Connect and load folders**, then choose the default folder and whether to save automatically.

## Good to know
- A file with the same name is never overwritten; the new one is saved as `… (2).pdf`.
- New folders typed in the app are created inside `Scans`.
- Logs: `docker compose logs -f`.
- The port is bound to `127.0.0.1`, so only Tailscale Serve exposes it, and only to your own devices.

## Settings (`.env`)
| Name | What it does |
|---|---|
| `SCAN_TOKEN` | Password the app must send (required) |
| `ICLOUD_SCANS` | The iCloud Drive folder to save into |
| `SCAN_ORIGINS` | Sites allowed to call the server (default `https://chrismcraft.github.io`) |
| `SCAN_DEPTH` | How many folder levels the app lists (default 3) |

# Doc Scanner

A document scanner for iPhone and iPad that replaces Genius Scan. It finds the page edges, straightens and cleans up each page, reads the text (OCR), names the file from what the document says, and saves a searchable PDF to iCloud Drive.

## What it does
- **Scan:** point the camera at a page. When the page edges are found and the phone is steady, it takes the picture by itself (turn **Auto** off to use the button). Keep going for more pages, then tap **Done**. You can also import photos you already took.
- **Fix pages:** tap a page to drag its corners (a magnifier shows exactly where the corner is), rotate it, delete it, move it earlier or later, or change its look: Color, Grayscale, Black & white or Original. Color and Grayscale remove shadows and make the paper white.
- **Read the text:** the text is read on the phone itself and hidden behind each page, so the PDF can be searched in Files and Spotlight and text can be selected and copied.
- **Smart names:** Claude reads the text and names the file, for example `2026-11-14 PG&E - Electric Bill.pdf`. You can change the pattern in Settings. Without a Claude key, names use the date found on the page and its first line.
- **Save:** tap **Share…** and choose **Save to Files** to pick any iCloud Drive folder, or send it by Mail or Messages. With the Mac Mini set up (below), **Save to iCloud** drops it straight into a chosen folder, and it can do that automatically after every scan. Claude can also pick the folder from the ones you have.
- **Library:** every scan stays in the app, searchable by name and by the text in it, until you delete it (or after 7 or 30 days, if you choose that in Settings).

An unfinished scan is kept if you leave the app, so you can carry on later.

## Install on your iPhone and iPad
1. Open **https://chrismcraft.github.io/doc-scanner/** in Safari.
2. Tap Share, then **Add to Home Screen**.
3. Open it from the Scanner icon and allow the camera when asked. The first scan downloads the scanner and text reader (about 17 MB) once. After that it works offline.

## Settings (on each device)
- **Anthropic API key** for smart names: create one at console.anthropic.com (add a few dollars of credit under Billing). Each document costs about a cent. The key is stored only on that device.
- **Mac Mini server address and password**, **default folder**, **Save automatically after each scan** and **Let Claude pick the folder**.
- Wendy's phone keeps its own settings, so it can default to a different folder.

## Saving straight into iCloud Drive (Mac Mini)
iPhone web apps aren't allowed to write into iCloud Drive folders by themselves, so the app sends each PDF to a small service on the Mac Mini. The Mini writes it into a folder inside its iCloud Drive, and iCloud syncs it to every device. If the Mini can't be reached (for example Tailscale is off), scans wait in the app and save themselves the next time it can.

Setup steps are in [`server/README.md`](server/README.md). It runs in Docker next to the golf sync server and is published with Tailscale Serve under `/scan`.

**For Wendy:** her phone needs the Tailscale app, signed in to your tailnet (or with the Mini shared to her). Files land in *your* iCloud Drive. To have them show up in hers, share the `Scans` folder with her from Finder or the Files app (Share › Share Folder) and she'll see it in her iCloud Drive.

## Files
- `index.html`: the whole app
- `manifest.webmanifest`, `sw.js`, `icon-*.png`: Home Screen install and offline use
- `vendor/`: OpenCV.js 4.10 (edge finding and straightening), Tesseract.js 7 with English data (text reading), pdf-lib 1.17 (building the PDF). Licenses in `vendor/licenses/`.
- `server/`: the Mac Mini save service

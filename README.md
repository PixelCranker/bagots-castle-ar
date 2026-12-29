# Bagot's Castle AR: prototype

Scan a QR code and see Bagot's Castle tower house on your phone, in AR.

Live site: https://pixelcranker.github.io/bagots-castle-ar/ (QR code: `/qr.html`)

| File | What it is |
|---|---|
| `index.html` | The page the QR code opens. Uses Google's `<model-viewer>`: Android opens Scene Viewer/WebXR, iPhone opens AR Quick Look (the iPhone `.usdz` is generated automatically from the `.glb`). |
| `qr.html` | Shows a printable QR code for the site's address. |
| `models/bagots-tower-v3-{bare,limewash}-tabletop.glb` | **Reconstruction v3** at 1:40 scale, bare stone and limewashed (the page switches between them). |
| `models/bagots-tower-v3-{bare,limewash}-fullsize.glb` | The same models at real size, for on-site AR later. |
| `docs/reconstruction-notes.md` | What every part of the model is based on (evidence vs. assumption), with questions for the volunteers. |
| `tools/build_tower.py` | Builds the tower in Blender from the dimensions at the top of the file. |
| `Reff/` | Reference photos, site plan and map (kept on this PC only, not published: third-party images). |
| `models/castle-placeholder.glb`, `tools/make-placeholder-castle.ps1` | The original placeholder castle (kept for reference). |
| `tools/serve.ps1` | Local preview server: http://localhost:8080/ |

## Rebuild the model

Needs Blender (free). It runs in the background; you don't need to open it.

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools\build_tower.py
```

## Preview on this PC

```powershell
powershell -ExecutionPolicy Bypass -File tools\serve.ps1
```

## Publish

Commit and push to `main`. GitHub Pages updates the live site in about a minute.

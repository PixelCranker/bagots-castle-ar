# Bagot's Castle AR: prototype

Scan a QR code and see a 3D castle on your phone, in AR.

| File | What it is |
|---|---|
| `index.html` | The page the QR code opens. Uses Google's `<model-viewer>`: Android opens Scene Viewer/WebXR, iPhone opens AR Quick Look (the iPhone `.usdz` is generated automatically from the `.glb`). |
| `qr.html` | Shows a printable QR code for the site's address. |
| `models/castle-placeholder.glb` | Placeholder castle. **Not historical**, it's only there to prove the setup works. |
| `tools/make-placeholder-castle.ps1` | Regenerates the placeholder model. `-Scale 0.025` = 1:40 (about 1.4 m across). |
| `tools/serve.ps1` | Local preview server: http://localhost:8080/ |

## Preview on this PC

```powershell
powershell -ExecutionPolicy Bypass -File tools\serve.ps1
```

## Put it online (needed for phones: AR requires HTTPS)

Either option is free:

- **Netlify Drop**: go to https://app.netlify.com/drop and drag this folder onto the page. You get an `https://….netlify.app` address straight away.
- **GitHub Pages**: push this folder to a GitHub repository, then Settings → Pages → deploy from the `main` branch.

Then open `https://<your-address>/qr.html`, print the QR code, and scan it with an iPhone and an Android phone.

## Swapping in the real model

Export from Blender as **glTF Binary (.glb)**, Y-up, real-world metres. Replace `models/castle-placeholder.glb` (or change `src` in `index.html`). Keep it under about 10–15 MB for quick loading on site.

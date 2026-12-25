# Zippto Night Owl — Public Interactive Dashboard

Static HTML / CSS / JavaScript + Plotly.js web replica of the verified 4-page **Zippto Night Owl** Power BI dashboard.

## Highlights
- **Zero backend required:** Runs entirely as static files (works on GitHub Pages and even locally by opening `index.html`).
- **Exact verified numbers:** Driven by pre-aggregated cubes in `data/validated_dashboard_data.json` (and `data/validated_dashboard_data.js` for `file://` compatibility).
- **All 4 pages & real interactive slicers:** `LAUNCH PERIOD`, `CITY`, `HOUR BAND`, and `EXPERIMENT GROUP`.
- **Dark Neon Power BI design preserved:** Exact `1920 × 1080` responsive-scaled layout.

## Structure
```text
public_dashboard/
├── index.html                        # 4-page layout & Power BI tab bar
├── style.css                         # Dark Neon design tokens
├── script.js                         # Plotly.js charts & slicer logic
├── data/
│   ├── validated_dashboard_data.json # Pre-aggregated verified data (78.3 KB)
│   └── validated_dashboard_data.js   # file://-compatible JS wrapper (58.7 KB)
├── assets/                           # Reserved for static media
├── DATA_SOURCE_MAPPING.md            # Visual → source file → scope mapping
├── COMPARISON_REPORT.md              # Power BI vs. Website comparison
└── README.md                         # This guide
```

## Local Preview
Double-click `public_dashboard/index.html` in your browser, **or** serve locally:
```powershell
cd D:\ISHU\Zippto-Night-Owl\public_dashboard
python -m http.server 8000
```
Then open `http://localhost:8000`.

## GitHub Pages Deployment (When Ready)
1. Commit and push `public_dashboard/` to `https://github.com/Ishwaryambika92/Zippto-Night-Owl`.
2. Open **Settings → Pages** in the GitHub repository.
3. Under **Build and deployment**, select **Deploy from a branch** → branch `master` → folder `/ (root)`.
4. Your public dashboard will be live at:
   `https://ishwaryambika92.github.io/Zippto-Night-Owl/public_dashboard/`

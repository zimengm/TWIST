# TWIST — soft robotics project site

A single-page research portfolio. The site is plain HTML, CSS, and JavaScript, with no package dependencies. Its claims distinguish physical observations, CAD revisions, and proposed tests.

## Run locally

```bash
python3 -m http.server 8000
```

Open `http://localhost:8000`. You can also open `index.html` directly, but a local server is better for checking asset paths.

## Build and check

```bash
python3 build.py
```

This verifies required files, unique IDs, and internal links, then copies the site to `dist/`. Preview the built output with `cd dist && python3 -m http.server 8000`.

## Update content

- Edit the six numbered section blocks in `index.html`. Keep observed work, design intent, and proposed tests distinct.
- The original visual system is in `styles.css`; submission refinements are in `refinement.css`, and landscape PDF rules are in `print.css`.
- `script.js` only highlights the current navigation section.
- Put new real photos or videos in `assets/` and add captions with dates, revision IDs, and what the evidence actually shows.
- For video, use `<video controls preload="metadata" poster="./assets/video-poster.jpg"><source src="./assets/test.mp4" type="video/mp4"></video>` and a caption that says whether the test is completed or planned.
- The site uses a photographed tabletop prototype, an early TPU/pump photo, and a V1.2 manual-rig CAD preview from the parent course folder. The photo copies have metadata removed. The V1.2 preview is not proof of a physical V1.2 test; its guide says only the earlier V1.1 fit coupon received physical feedback.
- The hero uses a still from `../final_video.mov`; the mechanism section embeds a compressed, muted copy at `assets/video/final-mechanism-demo.mp4`. The source video remains untouched. Its hand-held bench demonstration shows bellows expansion and linked arm motion; it is not a calibrated contact-transfer test or proof that the separate V36/V38 CAD assembly has been printed and verified.
- Still needed: dated V36/V38 build photos and a calibrated contact-transfer test.
- The latest mechanism section uses V36/V38 STEP geometry. The earlier V4 drawing remains in the parent course folder as historical reference and is not presented as the current architecture.
- Evaluation now treats rotor angle in free motion and displacement of a separate compliant contact analog under load as two distinct proposed measurements. Do not substitute rigid-rotor arc length for measured contact transfer.

## CAD and measurement provenance

`tools/generate_cad_views.py` reads the original `final iterations/TWIST_V36_ASSEMBLY.step` and `TWIST_V38_COVER_RIGHT_WINDOW_FIXED.step` in the parent folder and writes three STEP-derived SVG line views into `assets/cad/`. Run it with `MPLCONFIGDIR=/tmp/twist-mpl python3 tools/generate_cad_views.py` from this folder. The exploded spacing is illustrative; it does not modify source geometry or prove component clearance. V36 is the latest complete assembly; V38 is a separate cover revision, not a verified assembled V38 device.

As of December 9, 2026, no measured serial CSV, independently measured rotor-angle series, or silicone-surface marker dataset is present in the workspace. `TWIST_air_test/README.md` defines the bench protocol and log columns. The video analysis below adds approximate visible-patch-center traces, not validated contact-transfer results. Retain original logs, trial IDs, and video calibration when adding final measurements.

## Video evidence and quantitative workflow

Four source clips and two photographs are in the parent `data/` folder. The website includes metadata-stripped photo copies and lightweight muted MP4 previews; originals are untouched. Run `MPLCONFIGDIR=/tmp/twist-mpl python3 tools/video_measure.py` from this folder to regenerate frame-level candidates, geometry-screened patch centers, a diagnostic trace plot, and the real-frame motion overlay. Detailed provenance and limits are in `../data/analysis/README.md`.

The user-reported outer frame edge (~65 mm) provides an approximate image scale; the outer disc diameter (~25 mm) is a cross-check. The tracked visible circular patch is **not** an independent silicone-surface marker. The angle, transfer ratio, and 1 mm target cannot be inferred from these clips as currently annotated. Add verified frame-level rotor angles and registered sheet-marker displacement to `../data/analysis/verified_measurements.csv`, then run `MPLCONFIGDIR=/tmp/twist-mpl python3 tools/final_metrics.py` to produce the three performance plots. The script emits no performance plot while that CSV is empty.

## Deploy

The project is not yet a Git repository and has no public URL. To publish on GitHub Pages after approval, create a repository with the **contents of this `Final_portfolio` folder at its root**, push to `main`, and set **Settings → Pages → Build and deployment → Source: GitHub Actions**. The included `.github/workflows/pages.yml` builds `dist/` and publishes it only when someone manually runs **Actions → Publish TWIST website → Run workflow**. A push alone does not deploy. GitHub will show the resulting public URL in the workflow's deployment job. The site uses relative paths so it also works under a repository subpath.

## Current evidence boundary

The content records early TPU tests, a manually rotated PLA contact test, soft contact exploration, V36/V38 CAD development, attempted silicone casting with curing failures, and a comparable Ecoflex 00-30 test that cured. The CAD line views are reproducible from original STEP files. The site does not claim that the final actuator works or that pneumatic, displacement, or perceptual performance has been measured.

# Web-D

Charan Vaddepally's personal site: one hand-written page, no build step, no JavaScript.

## Run locally

Serve the folder that contains `Web-D`, so the site lives under `/Web-D/` exactly as on GitHub Pages:

```sh
cd ..                          # the folder that contains Web-D
python3 -m http.server 5500
open http://localhost:5500/Web-D/
```

## Layout

| Path | What it holds |
| --- | --- |
| `index.html` | All content: intro, experience, skills, projects, education, favourites, 2021 |
| `assets/site.css` | Colours (light and dark via `light-dark()`), type, layout. The fonts themselves are loaded in `index.html`'s `<head>` |
| `assets/img/portrait.jpg` | The photo; replace it in place (square, 400×400 or larger) |
| `assets/2021/` | Media from the 2021 version of this repo |
| `tools/check.py` | Reference checker (standard-library Python) |

## Editing

- **New job:** copy an `<article class="entry">` to the top of `#work` and give the previous entry an end date in place of "now". If the role or city changes, also update the kicker, the `<title>` and the two descriptions in `<head>`. No CSS changes needed.
- **New favourite:** copy an `<li>` in a `.shelf`; the video ID goes in both the link and the thumbnail URL (the checker flags a mismatch).
- **Paths stay relative** (no leading `/`), or they break under `/Web-D/`.

## Check

```sh
python3 tools/check.py           # local files exist, #ids exist, no root-absolute paths
python3 tools/check.py --online  # also confirms the YouTube videos and GitHub repos still exist
```

## Deploy

GitHub → Settings → Pages → *Deploy from a branch* → `master`, `/ (root)`.
The site is then served at <https://charan2k.github.io/Web-D/>.

## History

This repo started in March 2021 as my first website (tables, a form, a login page, a Wikipedia iframe).
That version lives in git history at `2cb2d3c`.

# Fractured Atlas — Video Production Workspace

> *"History, broken at the hinge."*

YouTube Long-Form Alternate History & Turning-Point Documentary Workspace (16:9, 8–12 min, DaVinci Resolve + AI Assets/Voiceover).

## Folder Map

- [`00_Brand/`](./00_Brand/) — Brand Bible ([`brand-kit.md`](./00_Brand/brand-kit.md)), color/font tokens ([`palette.json`](./00_Brand/palette.json)), `Logos/`, and `Templates/`.
- [`01_Scripts/`](./01_Scripts/) — Episode scripts, fact-checks, and [`episode-template.md`](./01_Scripts/episode-template.md).
- [`02_Footage/`](./02_Footage/) — Source visuals split by `Archival/`, `Maps/`, `AI_B-Roll/`, `A-Roll/`, `B-Roll/`, and `Screen_Recordings/`.
- [`03_Audio/`](./03_Audio/) — `Voiceover/` (baritone narration), `Music/` (ambient/tension beds), and `SFX/` (sub-booms, gold fracture stings, clockwork).
- [`04_Assets/`](./04_Assets/) — `Map_Templates/`, `Graphics/`, `LUTs/`, `Fonts/` (Cinzel, Inter), and `Overlays/` (film grain, dust, vignettes).
- [`05_Projects/`](./05_Projects/) — `DaVinci_Resolve/` databases/projects and `Episode_Template/` (duplicate per episode as `EP01_<Slug>/`).
- [`06_Exports/`](./06_Exports/) — `Drafts/` for pacing passes and `Finals/` for `-14 LUFS` masters.
- [`07_Thumbnails/`](./07_Thumbnails/) — Split-Reality thumbnail candidates and [`thumbnail-checklist.md`](./07_Thumbnails/thumbnail-checklist.md).

## Starting a New Episode

1. Copy `01_Scripts/episode-template.md` to `01_Scripts/EP01_<Slug>.md` and lock your title + thumbnail concept first.
2. Duplicate `05_Projects/Episode_Template/` to `05_Projects/DaVinci_Resolve/EP01_<Slug>/`.
3. Stage per-chapter voiceover `.wav` files in `03_Audio/` before locking edit cuts.
4. Export to `06_Exports/Finals/` at `-14 LUFS` and test 3 thumbnails from `07_Thumbnails/`.

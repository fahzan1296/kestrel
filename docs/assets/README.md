# Brand & Documentation Assets

Visual assets for the Kestrel project, used by the root `README.md`, the
`docs/` pages, and the Hugging Face model card. Files are downscaled to a
web-friendly width and re-encoded so the repository stays light.

## Layout

```
header/       section headers, grouped by topic
  engine/     features, architecture, benchmarks, documentation
  release/    changelog, installation, training pipeline
  repository/ repository layout, contributing, decisions
banner/       hero banner, footer banner, social preview
divider/      divider ornament between sections
ikon/         logo seal, app icon, favicons
```

Every folder stays within the repository limit of 5 files per folder.

## Usage

```markdown
<!-- from the repository root README.md -->
<p align="center">
  <img src="docs/assets/banner/hero-banner.jpg" alt="Kestrel chess engine" width="100%" />
</p>

<!-- from a page inside docs/ -->
<p align="center">
  <img src="assets/header/release/header-installation.jpg" alt="Getting started" width="100%" />
</p>

<!-- from a page one level deeper, e.g. models/README.md -->
<p align="center">
  <img src="../docs/assets/divider/divider-ornament.jpg" alt="" width="60%" />
</p>
```

Paths are relative to the file that renders them, so each snippet above shows
the prefix for its location. GitHub's social preview image is
`docs/assets/banner/social-preview-1280x640.png` (upload it under
**Settings → General → Social preview**); the avatar emblem belongs to the
project profile, not to the repository.

## License

The assets are part of this repository and are covered by the Apache License
2.0 (see [`LICENSE`](../../LICENSE)).

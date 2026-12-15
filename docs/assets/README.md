# Brand & Documentation Assets

Visual assets for the Kestrel project, used by the root `README.md`, the
`docs/` pages, and the Hugging Face model card. Layout follows the mapping in
the original brand package; files are downscaled to a web-friendly width and
re-encoded so the repository stays light.

## Layout

```
assets/
  banner/   hero, footer, social preview
  header/   section headers, grouped by topic
    mesin/    features, architecture, benchmarks, documentation
    rilis/    changelog, installation, training pipeline
    repo/     repository layout, contributing, decisions, lichess bot
  ikon/     logo seal, app icon, favicons
  pisah/    divider ornament between sections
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
  <img src="assets/header/rilis/header-installation.jpg" alt="Getting started" width="100%" />
</p>

<!-- from a page one level deeper, e.g. models/README.md -->
<p align="center">
  <img src="../docs/assets/pisah/divider-ornament.jpg" alt="" width="60%" />
</p>
```

Paths are relative to the file that renders them, so each snippet above shows
the prefix for its location. GitHub's social preview image is
`assets/banner/social-preview-1280x640.png` (upload it under
**Settings → General → Social preview**); the avatar emblem belongs to the
project profile, not to the repository.

## License

The assets are part of this repository and are covered by the Apache License
2.0 (see [`LICENSE`](../../LICENSE)).

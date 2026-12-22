---
okf_version: "0.3"
title: "oriz-screen-watch knowledge"
description: "Repository scope, commands, and navigation for oriz-screen-watch within the ORIZ site family."
license: AGPL-3.0-or-later
---

# oriz-screen-watch knowledge

Legacy stock value-score tracker checkout; the top-level deploy table now keeps its former host as a redirect to /apps/screen-watch/.

## Scope and ownership

- Checkout: `subs/oriz-screen-watch` inside `oriz-site`.
- This repository owns its local source, commands, architecture, decisions, and review lessons. Family policy and routing belong to the [ORIZ umbrella](../../../okf/index.md).
- Catalog path: `/apps/`; declared category: `apps`. Manifest status is catalog metadata, not a fresh deployment check.
- This checkout has no checked-out child repositories declared in its root `.gitmodules`.

## Commands

Commands below are taken from the checked-out package manifests. Run them in the listed directory; deploy and publishing commands are not implied by a build.

### `site`

Source: [site/package.json](../site/package.json).

`pnpm install` installs this package.

| Command | Script |
| --- | --- |
| `pnpm run dev` | `astro dev` |
| `pnpm run build` | `astro build && node scripts/copy-data.mjs` |
| `pnpm run preview` | `astro preview` |
| `pnpm run test` | `vitest run` |

## Local sources

- [README.md](../README.md)
- [AGENTS.md](../AGENTS.md)
- [oriz.json](../oriz.json)

Package scripts and `.gitmodules` describe this checkout. Older README names and URLs may describe a retired deployment; use the umbrella route table before deploying.

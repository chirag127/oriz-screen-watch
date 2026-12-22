# oriz-screen-watch - agent guide

## Commands

Run in `site`; commands come from `site/package.json`.

- Install: `pnpm install`.
- dev: `pnpm run dev`.
- build: `pnpm run build`.
- test: `pnpm run test`.
- preview: `pnpm run preview`.

## Ownership

- This scope is `subs/oriz-screen-watch` inside the ORIZ family.
- Repository knowledge: [okf/index.md](./okf/index.md).
- Family instructions: [oriz-site AGENTS.md](../../AGENTS.md).
- Workspace standards: [C:/ws/AGENTS.md](../../../../../../AGENTS.md).
- Put implementation details and review lessons in the owning repository bundle. Work in the child first, then update parent Git pointers bottom-up.

## Rules

- Missing ratios remain null; never invent market data. Validate the source DOM before changing a scraper.
- Keep scoring deterministic and notifications deduplicated. Persist scraped state before the next run.
- The current dashboard is /apps/screen-watch/; legacy checkouts and the old subdomain are not new deployment targets.
- Keep credentials out of tracked files. Preserve existing child work. Do not create CLAUDE.md or log.md.

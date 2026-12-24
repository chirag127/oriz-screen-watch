import { copyFileSync, mkdirSync, rmSync } from 'node:fs'

// Only the dashboard snapshot is public; notification state and local files are not.
rmSync('dist/data', { recursive: true, force: true })
mkdirSync('dist/data', { recursive: true })
copyFileSync('../data/stocks.json', 'dist/data/stocks.json')

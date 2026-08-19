# Next.js frontend for the notes portfolio.
#
# Public site: chess archive, experience, homepage. Django remains
# source of truth for API, admin, 2FA, and downloads.
#
# Local:
#   1. Start Django:  cd notes && python manage.py runserver
#   2. Copy env:      cp .env.example .env.local
#   3. Start Next:    npm run dev
#   4. Open:          http://127.0.0.1:3000
#
# Chess game pages embed Lichess (`frame-src` in Next middleware + Django CSP)
# and show a PGN block next to PGN tags. Descriptions come from Django
# (manual text or GigaChat via Celery — frontend only displays them).
#
# Health: GET /api/health/ on Django via DRF.
## Scripts

- `npm run dev` — development server
- `npm run build` — production build
- `npm run start` — serve production build
- `npm run lint` — ESLint

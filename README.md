# MacroHub

Educational platform for learning Microsoft Excel and VBA macros (Django 4.2).

## Quick start (development)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r req.txt
cp .env.example .env          # then fill in real values
python manage.py migrate      # safe: no new migrations were added
python manage.py compilemessages   # requires GNU gettext (compiled .mo files are also committed)
python manage.py runserver
```

Open http://127.0.0.1:8000/ (redirects to the login/registration flow).

For local development without SMTP, set
`EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` in `.env`;
verification codes are then printed to the console.

## Tests

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test account macros
```

## Project layout

```
macrohub/          settings (env-driven), urls, env helper, dev media view
account/           e-mail based registration/login (views.py = HTTP, services.py = logic)
macros/            lessons, videos, tests, assignments
  services.py      catalog queries, test scoring, submission rules
  helpers/youtube.py  isolated YouTube API integration (safe without an API key)
templates/
  base.html               HTML skeleton, theme bootstrapping
  partials/               language selector + theme toggle, flash messages
  account/base_auth.html  layout for authentication pages
  macros/base.html        layout with sidebar + header
  macros/partials/        hero, video card, code block, video player
static/
  css/base/theme.css      design tokens (light/dark) + shared components
  css/base/layout.css     sidebar/header/main layout
  css/macros/style.css    catalog/list pages, tests, assignments
  css/macros/mavzu.css    lesson detail pages
  css/account/auth.css    authentication pages
  js/theme.js             theme manager (loaded in <head>, no flash)
  js/app.js               sidebar, loader, messages, copy code, video player
locale/{uz,ru,en}/        translations (default language: Uzbek)
scripts/fill_translations.py  curated translations -> .po files
```

## Languages

Uzbek (default), Russian and English via Django's i18n (`LocaleMiddleware`,
`set_language` at `/i18n/setlang/`, choice stored in the `macrohub_language` cookie).
URLs are unchanged (no language prefix).

Updating translations after changing templates:

```bash
python manage.py makemessages -l uz -l ru -l en --ignore=.venv --no-obsolete
# add new strings to scripts/fill_translations.py, then:
python scripts/fill_translations.py
python manage.py compilemessages --ignore=.venv
```

### Educational content (database)

Lesson, test and assignment content is stored once, in its original language
(Uzbek), and is **not** translated automatically. A safe future approach:
add nullable per-language fields (e.g. `title_ru`, `title_en`, or use
`django-modeltranslation`) through an additive migration, show the translated
field when present and fall back to the original Uzbek text otherwise.
Translations must be written by people; existing records stay untouched.

## Theme

Light/Dark mode via `<html data-theme="light|dark">`. An explicit choice is stored
in `localStorage` (`macrohub-theme`); on the first visit the OS
`prefers-color-scheme` is used. All colours come from CSS custom properties in
`static/css/base/theme.css`.

## Production notes

Set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`,
`DJANGO_CSRF_TRUSTED_ORIGINS`, run `python manage.py collectstatic`, and serve
`/static/` and `/media/` from the web server. **Do not expose `media/yechimlar/`**
(student solutions); they are delivered by the permission-checked view
`/macros/topshiriqlar/yechim/<id>/fayl/`.

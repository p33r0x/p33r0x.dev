# p33r0x.dev

The project documentation site — a static site built from the markdown
sources of the sibling repositories and the Doxygen output of the core.
Same style as [p33r0x.io](https://p33r0x.io) (console/cyberpunk).

## Requirements

- python3 with mistune (`dev-python/mistune`);
- a configured core build: `cmake --preset dev` (the script also runs
  `cmake --build build/dev --target doc` on demand for the API docs);
- the bot build is optional — without it the bot API docs are skipped.

## Build

```sh
./build_site.py                  # output -> ./site (gitignored)
./build_site.py --with-security  # also render SECURITY.md (the audit)
```

Repository locations can be overridden: `--core`, `--bot`, `--top`, `--out`.

## Structure

- `build_site.py` — the builder: markdown → HTML (mistune, table/task-list
  plugins), heading ids + a contents box for long documents, local-link
  remapping, Doxygen copy + theme injection;
- `templates/` — the page templates (document page, landing);
- `css/`, `js/`, `img/` — the theme (from p33r0x.io + the docs styles);
- `theme/doxygen.css` — the p33r0x console theme for the Doxygen output:
  the builder injects it (plus the site header with the navigation and
  the language switch) into the copied API trees, so the core/bot
  repositories keep their stock Doxygen;
- `site/` — the generated site (not in git).

The generated tree:

```
site/
├── index.html   landing (RU/EN; first visit follows the browser language)
├── ru/          Russian docs: plan, versioning, i18n, risks, phase0,
│                core README, bot README + api/ (core Doxygen RU)
│                + api-bot/ (bot Doxygen RU)
└── en/          English docs: the full set (plan, versioning, i18n,
│                 risks, phase0, readmes) + api/ + api-bot/
```

All project documents are bilingual — `.ru.md` / `.en.md` pairs in the core
repository; both language trees render the full set.

## Deployment

Any static host: copy `site/` into the nginx root (or publish via GitHub
Pages). There is no server-side logic.

The nginx site template (a server-config include with TLS, the security
headers, the CSP and the caching) lives in `nginx/p33r0x-dev.conf`; the
deployment package installs it together with the site under
`/usr/share/p33r0x/site-dev`.

Russian version: [README.ru.md](README.ru.md).

SPDX-License-Identifier: GPL-3.0-or-later
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alexey Shvetsov <alexxyum@gmail.com>
"""Build the p33r0x.dev static documentation site.

The markdown sources come from the sibling repositories (core, bot) and
the top-level directory (SECURITY.md); the API documentation is the
Doxygen output of the core build (built on demand via cmake, target
`doc`). The result is a fully static site in --out (default: ./site) —
deploy it to any static host (nginx root, GitHub Pages, ...).

Requirements: python3 with mistune (dev-python/mistune); cmake + the
configured core build for the Doxygen part.

Usage:
    ./build_site.py [--core PATH] [--bot PATH] [--top PATH] [--out PATH]
                    [--with-security]

SPDX-License-Identifier: GPL-3.0-or-later
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import mistune
except ImportError:
    sys.exit("error: mistune not found — install dev-python/mistune")

HERE = Path(__file__).resolve().parent

# --- page definitions --------------------------------------------------------
#
# src: language -> (repo, path relative to the repo root). The repos are
# resolved from --core / --bot / --top (defaults: the sibling directories).
# "optional" pages are only built with --with-security.

PAGES = [
    {
        "slug": "readme",
        "src": {"ru": ("core", "README.ru.md"), "en": ("core", "README.en.md")},
        "title": {"ru": "README ядра", "en": "Core README"},
    },
    {
        "slug": "bot",
        "src": {"ru": ("bot", "README.ru.md"), "en": ("bot", "README.en.md")},
        "title": {"ru": "README бота", "en": "Bot README"},
    },
    {
        "slug": "plan",
        "src": {"ru": ("core", "PLAN.ru.md"), "en": ("core", "PLAN.en.md")},
        "title": {"ru": "План разработки", "en": "Development plan"},
    },
    {
        "slug": "versioning",
        "src": {"ru": ("core", "docs/VERSIONING.ru.md"),
                "en": ("core", "docs/VERSIONING.en.md")},
        "title": {"ru": "Версионность протокола", "en": "Protocol versioning"},
    },
    {
        "slug": "protocol",
        "src": {"ru": ("core", "docs/PROTOCOL.ru.md"),
                "en": ("core", "docs/PROTOCOL.en.md")},
        "title": {"ru": "Спецификация протокола", "en": "Protocol specification"},
    },
    {
        "slug": "i18n",
        "src": {"ru": ("core", "docs/I18N.ru.md"),
                "en": ("core", "docs/I18N.en.md")},
        "title": {"ru": "Локализация (gettext)", "en": "Localization (gettext)"},
    },
    {
        "slug": "risks",
        "src": {"ru": ("core", "docs/RISKS.ru.md"),
                "en": ("core", "docs/RISKS.en.md")},
        "title": {"ru": "Риски проекта", "en": "Project risks"},
    },
    {
        "slug": "phase0",
        "src": {"ru": ("core", "docs/PHASE0.ru.md"),
                "en": ("core", "docs/PHASE0.en.md")},
        "title": {"ru": "Крипто-PoC (фаза 0)", "en": "Crypto PoC (phase 0)"},
    },
    {
        "slug": "seed-node",
        "src": {"ru": ("core", "docs/SEED_NODE.ru.md"),
                "en": ("core", "docs/SEED_NODE.en.md")},
        "title": {"ru": "Развёртывание seed-узла", "en": "Deploying the seed node"},
    },
    {
        "slug": "relay-guide",
        "src": {"ru": ("core", "docs/RELAY_GUIDE.ru.md"),
                "en": ("core", "docs/RELAY_GUIDE.en.md")},
        "title": {"ru": "Руководство оператора реле",
                  "en": "Relay operation guide"},
    },
    {
        "slug": "threat-model",
        "src": {"ru": ("core", "docs/THREAT_MODEL.ru.md"),
                "en": ("core", "docs/THREAT_MODEL.en.md")},
        "title": {"ru": "Модель угроз", "en": "Threat model"},
    },
    {
        "slug": "security",
        "src": {"ru": ("top", "SECURITY.md")},
        "title": {"ru": "Аудит безопасности"},
        "optional": True,
    },
]

# Navigation per language: (href, label). Kept minimal and identical across
# languages - the individual documents are grouped by type on the index page
# (and cross-linked from DOC_LINKS), so the top menu carries only the homes
# and the external links. The RU/EN switch is rendered separately
# (lang_switch_html), not part of this list.
NAV = {
    "ru": [
        ("index.html", "доки"),
        ("https://p33r0x.io", "p33r0x.io"),
        ("https://github.com/p33r0x", "GitHub"),
    ],
    "en": [
        ("index.html", "docs"),
        ("https://p33r0x.io", "p33r0x.io"),
        ("https://github.com/p33r0x", "GitHub"),
    ],
}

# Local markdown links remapped into the site: basename -> per-language
# href (relative to a page of that language).
DOC_LINKS = {
    "PLAN.ru.md": {"ru": "plan.html", "en": "../ru/plan.html"},
    "PLAN.en.md": {"ru": "../en/plan.html", "en": "plan.html"},
    "VERSIONING.ru.md": {"ru": "versioning.html", "en": "../ru/versioning.html"},
    "VERSIONING.en.md": {"ru": "../en/versioning.html", "en": "versioning.html"},
    "PROTOCOL.ru.md": {"ru": "protocol.html", "en": "../ru/protocol.html"},
    "PROTOCOL.en.md": {"ru": "../en/protocol.html", "en": "protocol.html"},
    "I18N.ru.md": {"ru": "i18n.html", "en": "../ru/i18n.html"},
    "I18N.en.md": {"ru": "../en/i18n.html", "en": "i18n.html"},
    "RISKS.ru.md": {"ru": "risks.html", "en": "../ru/risks.html"},
    "RISKS.en.md": {"ru": "../en/risks.html", "en": "risks.html"},
    "PHASE0.ru.md": {"ru": "phase0.html", "en": "../ru/phase0.html"},
    "PHASE0.en.md": {"ru": "../en/phase0.html", "en": "phase0.html"},
    "SEED_NODE.ru.md": {"ru": "seed-node.html", "en": "../ru/seed-node.html"},
    "SEED_NODE.en.md": {"ru": "../en/seed-node.html", "en": "seed-node.html"},
    "RELAY_GUIDE.ru.md": {"ru": "relay-guide.html", "en": "../ru/relay-guide.html"},
    "RELAY_GUIDE.en.md": {"ru": "../en/relay-guide.html", "en": "relay-guide.html"},
    "THREAT_MODEL.ru.md": {"ru": "threat-model.html", "en": "../ru/threat-model.html"},
    "THREAT_MODEL.en.md": {"ru": "../en/threat-model.html", "en": "threat-model.html"},
    "README.ru.md": {"ru": "readme.html", "en": "../ru/readme.html"},
    "README.en.md": {"ru": "../en/readme.html", "en": "readme.html"},
    "SECURITY.md": {"ru": "security.html", "en": "../ru/security.html"},
}

# --- markdown conversion ------------------------------------------------------

MD = mistune.create_markdown(plugins=["table", "task_lists"])

# Active-content patterns that must never appear in the markdown sources
# outside fenced code blocks. The builder serves the sources as HTML and
# mistune passes raw HTML through; the sources are trusted repo content and
# this guard is the supply-chain line: a hostile edit fails the build
# instead of reaching the visitors. Fenced code is escaped by the converter
# and skipped by the check.
_DANGEROUS = re.compile(
    r"<\s*(script|iframe|object|embed|svg|math|meta|link|base|form)\b"
    # event handlers: on + 3+ letters (onclick/onload/oncut...) — the {3,}
    # keeps ordinary prose words like "only=" out of the pattern
    r"|\son[a-z]{3,}\s*=|javascript:", re.IGNORECASE)


def check_source(path: Path, text: str) -> None:
    """Fail the build when a markdown source carries active content outside
    fenced code blocks."""
    in_fence = False
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = _DANGEROUS.search(line)
        if m:
            sys.exit(
                f"error: {path}:{i}: active content in the markdown source "
                f"({m.group(0)!r}) — the builder serves the sources as HTML; "
                f"remove it or move it into a fenced code block")

# CI badges live in the git READMEs — they are meaningful on GitHub, but
# not on the site: the CSP (img-src 'self' data:) blocks the badge images
# from github.com, and the site stays self-contained (no external requests).
# The builder strips the badge line when rendering the markdown sources.
_CI_BADGE_LINE = re.compile(
    r"^(?:Build status|Статус сборки): "
    r"\[!\[CI\]\(https://github\.com/[^)]*\)\]\(https://github\.com/[^)]*\)\n?",
    re.MULTILINE)

_TAG_RE = re.compile(r"<[^>]+>")
_HEADING_RE = re.compile(r"<h([23])>(.*?)</h\1>", re.S)


def slugify(text: str) -> str:
    """A URL-safe slug from a heading's visible text (unicode kept)."""
    text = _TAG_RE.sub("", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    text = re.sub(r" +", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text or "sec"


def add_heading_ids(html_text: str):
    """Add id attributes to the h2/h3 headings; return (html, headings).

    headings is a list of (level, visible_text, id) in document order.
    """
    headings = []
    used = {}

    def repl(m):
        level, inner = m.group(1), m.group(2)
        text = _TAG_RE.sub("", inner).strip()
        hid = slugify(text)
        n = used.get(hid, 0)
        used[hid] = n + 1
        if n:
            hid = f"{hid}-{n}"
        headings.append((level, text, hid))
        return f'<h{level} id="{hid}">{inner}</h{level}>'

    return _HEADING_RE.sub(repl, html_text), headings


def build_toc(headings, lang: str) -> str:
    """The contents box for long documents (4+ h2 headings)."""
    if sum(1 for h in headings if h[0] == "2") < 4:
        return ""
    title = "Содержание" if lang == "ru" else "Contents"
    items = []
    for level, text, hid in headings:
        cls = ' class="l3"' if level == "3" else ""
        items.append(f'<li{cls}><a href="#{hid}">{text}</a></li>')
    return (
        f'<nav class="toc" aria-label="{title}">'
        f'<div class="toc-title">{title}</div>'
        f'<ul>{"".join(items)}</ul></nav>'
    )


def insert_toc(html_text: str, toc: str) -> str:
    """Put the TOC right after the document's first h1 (or at the top)."""
    if not toc:
        return html_text
    parts = html_text.split("</h1>", 1)
    if len(parts) == 2:
        return parts[0] + "</h1>" + toc + parts[1]
    return toc + html_text


def remap_links(html_text: str, lang: str) -> str:
    """Point local markdown links at the generated site pages."""

    def fix(m):
        target = m.group(1)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            return m.group(0)
        base = target.rsplit("/", 1)[-1]
        entry = DOC_LINKS.get(base)
        if entry is None or lang not in entry:
            return m.group(0)
        return f'href="{entry[lang]}"'

    return re.sub(r'href="([^"]+)"', fix, html_text)


# --- page rendering -----------------------------------------------------------


def load_template(templates: Path, name: str) -> str:
    return (templates / name).read_text(encoding="utf-8")


def fill(template: str, values: dict) -> str:
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template


def build_nav(lang: str, current: str) -> str:
    items = []
    for href, label in NAV[lang]:
        cls = ' class="active"' if href == current else ""
        items.append(f'<a href="{href}"{cls}>{label}</a>')
    return "\n      ".join(items)


def lang_switch_html(lang: str, self_href: str, other_href: str) -> str:
    """The RU/EN switcher in the p33r0x.io style: two links with a separator,
    the current language active. The dev site has separate pages per language,
    so the switcher navigates to the twin page."""

    def btn(l: str, href: str) -> str:
        cls = ' class="active"' if l == lang else ""
        return f'<a href="{href}"{cls}>{l.upper()}</a>'

    ru_href = self_href if lang == "ru" else other_href
    en_href = self_href if lang == "en" else other_href
    return ('<span class="lang-switch">' + btn("ru", ru_href) +
            '<span class="sep">/</span>' + btn("en", en_href) + "</span>")


def twin_href(page: dict, lang: str) -> str:
    """The other-language page of a document: its twin, else the other home."""
    other = "en" if lang == "ru" else "ru"
    if other in page["src"]:
        return f"../{other}/{page['slug']}.html"
    return f"../{other}/index.html"


def render_doc_page(templates: Path, lang: str, title: str, nav_current: str,
                    content: str, toc: str, page: dict) -> str:
    return fill(load_template(templates, "doc.html"), {
        "lang": lang,
        "title": f"{title} — p33r0x docs",
        "nav": build_nav(lang, nav_current),
        "content": insert_toc(content, toc),
        "lang_switch": lang_switch_html(
            lang, f"{page['slug']}.html", twin_href(page, lang)),
    })


def index_cards(lang: str) -> str:
    """The document grid on the language index pages, grouped by type: a
    section heading (category label) above each grid of cards."""
    if lang == "ru":
        groups = [
            ("Начало работы и развёртывание", [
                ("readme.html", "README ядра", "Сборка, установка, CLI."),
                ("bot.html", "README бота", "IRC-бот rendezvous."),
                ("seed-node.html", "Развёртывание seed-узла",
                 "VPS: relayd, DHT, addr-echo, DNS-seed."),
                ("relay-guide.html", "Руководство оператора реле",
                 "Эксплуатация: федерация, мониторинг, траблшутинг."),
            ]),
            ("Архитектура и проект", [
                ("plan.html", "План разработки",
                 "Архитектура, криптография, протокол, фазы."),
                ("versioning.html", "Версионность протокола",
                 "Криптонаборы, миграция, постквантовый путь."),
                ("protocol.html", "Спецификация протокола",
                 "Wire-форматы: рукопожатие, конверт, DHT, реле."),
                ("i18n.html", "Локализация (gettext)",
                 "Дизайн и workflow локализации."),
                ("risks.html", "Риски проекта", "Реестр рисков."),
                ("threat-model.html", "Модель угроз",
                 "Активы, противники, угрозы и меры."),
                ("phase0.html", "Крипто-PoC (фаза 0)",
                 "Проверка криптографических примитивов."),
            ]),
            ("Справочник API", [
                ("api/index.html", "API ядра (Doxygen)", "Справочник кода ядра: EN и RU."),
                ("api-bot/index.html", "API бота (Doxygen)", "Справочник кода бота: EN и RU."),
            ]),
        ]
    else:
        groups = [
            ("Getting started and deployment", [
                ("readme.html", "Core README", "Build, install, CLI."),
                ("bot.html", "Bot README", "The IRC rendezvous bot."),
                ("seed-node.html", "Deploying the seed node",
                 "VPS: relayd, DHT, addr-echo, DNS-seed."),
                ("relay-guide.html", "Relay operation guide",
                 "Operations: federation, monitoring, troubleshooting."),
            ]),
            ("Architecture and project", [
                ("plan.html", "Development plan",
                 "Architecture, crypto, protocol, phases."),
                ("versioning.html", "Protocol versioning",
                 "Crypto suites, migration, the PQ path."),
                ("protocol.html", "Protocol specification",
                 "Wire formats: handshake, envelope, DHT, relay."),
                ("i18n.html", "Localization (gettext)",
                 "Design and workflow."),
                ("risks.html", "Project risks", "The risk register."),
                ("threat-model.html", "Threat model",
                 "Assets, adversaries, threats and mitigations."),
                ("phase0.html", "Crypto PoC (phase 0)",
                 "Verification of the GOST primitives."),
            ]),
            ("API reference", [
                ("api/index.html", "Core API (Doxygen)", "The core code reference: EN and RU."),
                ("api-bot/index.html", "Bot API (Doxygen)", "The bot code reference: EN and RU."),
            ]),
        ]
    out = []
    for title, cards in groups:
        out.append(f'<h2 class="doc-group">{title}</h2>')
        items = [
            f'<a class="card doc-card" href="{href}"><h3>{name}</h3><p>{desc}</p></a>'
            for href, name, desc in cards
        ]
        out.append('<div class="grid">\n' + "\n".join(items) + "\n</div>")
    return "\n".join(out)


# --- Doxygen ------------------------------------------------------------------


def doxygen_src(repo: Path, required: bool):
    """The repo's Doxygen output (build/dev/docs/{en,ru}/html), building it
    on demand; None when unavailable and the repo is optional."""
    src = {lang: repo / f"build/dev/docs/{lang}/html" for lang in ("en", "ru")}
    if all(p.is_dir() for p in src.values()):
        return src
    build_dir = repo / "build/dev"
    if not build_dir.is_dir():
        if required:
            sys.exit(
                "error: the core build/dev directory is missing — run\n"
                "  cmake --preset dev\n"
                "in the core repository first (the site needs its Doxygen output)")
        print(f"warning: {repo} has no build/dev — its API docs are skipped")
        return None
    print(f"building the Doxygen docs in {repo} (target doc) ...")
    subprocess.run(["cmake", "--build", str(build_dir), "--target", "doc"],
                   check=True)
    return src


def _rel(target: Path, start: Path) -> str:
    """The relative prefix from start to target (always with a trailing /
    or empty when they are the same directory)."""
    r = os.path.relpath(target, start).replace(os.sep, "/")
    return "" if r == "." else r + "/"


def style_doxygen_tree(api_dir: Path, lang_dir: Path, site_root: Path,
                       lang: str, api_name: str) -> None:
    """Restyle a copied Doxygen tree with the p33r0x theme: drop in the
    override stylesheet and inject the site header (the same one as the
    docs pages: brand, navigation, language switch) into every page. The
    repos keep their stock Doxygen — the theme lives here only."""
    css_name = "p33r0x-doxygen.css"
    shutil.copyfile(HERE / "theme" / "doxygen.css", api_dir / css_name)
    other = "en" if lang == "ru" else "ru"
    for page in sorted(api_dir.rglob("*.html")):
        rel_css = _rel(api_dir, page.parent)
        rel_lang = _rel(lang_dir, page.parent)
        rel_site = _rel(site_root, page.parent)
        # The language switch points at the twin page in the other language
        # tree (Doxygen generates the same file names per language).
        rel_other = _rel(site_root / other / api_name, page.parent)
        nav = []
        for href, label in NAV[lang]:
            if href.startswith(("http://", "https://")):
                nav.append(f'<a href="{href}">{label}</a>')
                continue
            active = ' class="active"' if href == f"{api_name}/index.html" else ""
            nav.append(f'<a href="{rel_lang}{href}"{active}>{label}</a>')
        header = (
            '<header class="p33r0x-docs-header">'
            f'<a class="brand" href="{rel_lang}index.html">'
            f'<img class="brand-logo" src="{rel_site}img/logo.svg" alt="" '
            'width="34" height="34">'
            '<span class="wordmark">p33r0x</span>'
            '<span class="wordmark-dim">docs</span></a>'
            f'<nav>{"".join(nav)}'
            + lang_switch_html(lang, page.name, f"{rel_other}{page.name}") +
            "</nav>"
            "</header>"
        )
        html = page.read_text(encoding="utf-8")
        html = html.replace(
            "</head>", f'<link rel="stylesheet" href="{rel_css}{css_name}">\n</head>', 1)
        html = re.sub(r"<body[^>]*>",
                      lambda m: m.group(0) + "\n" + header, html, count=1)
        page.write_text(html, encoding="utf-8")


def install_api(repo_src: dict, out: Path, lang: str, api_name: str) -> None:
    dst = out / lang / api_name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(repo_src[lang], dst)
    style_doxygen_tree(dst, out / lang, out, lang, api_name)
    print(f"API docs ({api_name}, {lang}) -> {dst.relative_to(out.parent)}/")


# --- main ----------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--core", type=Path, default=Path("../p33r0x"),
                        help="the core repository (default: ../p33r0x)")
    parser.add_argument("--bot", type=Path, default=Path("../p33r0x-irc-bot"),
                        help="the bot repository (default: ../p33r0x-irc-bot)")
    parser.add_argument("--top", type=Path, default=None,
                        help="the project top directory (default: the core's parent)")
    parser.add_argument("--out", type=Path, default=Path("site"),
                        help="the output directory (default: ./site)")
    parser.add_argument("--with-security", action="store_true",
                        help="also render SECURITY.md (the audit report)")
    args = parser.parse_args()

    core = args.core.resolve()
    bot = args.bot.resolve()
    top = (args.top.resolve() if args.top else core.parent)
    out = args.out.resolve()
    roots = {"core": core, "bot": bot, "top": top}
    templates = Path(__file__).resolve().parent / "templates"

    if not core.is_dir():
        sys.exit(f"error: core repository not found: {core}")
    out.mkdir(parents=True, exist_ok=True)

    # Static assets (theme, logo, landing script).
    here = Path(__file__).resolve().parent
    for sub in ("css", "js", "img"):
        dst = out / sub
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(here / sub, dst)

    # Landing page.
    shutil.copyfile(templates / "landing.html", out / "index.html")

    # Language index pages (the document grids).
    for lang in ("ru", "en"):
        title = "Документация" if lang == "ru" else "Documentation"
        content = index_cards(lang)
        page = fill(load_template(templates, "doc.html"), {
            "lang": lang,
            "title": f"{title} — p33r0x docs",
            "nav": build_nav(lang, "index.html"),
            "content": content,
            "lang_switch": lang_switch_html(
                lang, "index.html",
                f"../{'en' if lang == 'ru' else 'ru'}/index.html"),
        })
        (out / lang).mkdir(exist_ok=True)
        (out / lang / "index.html").write_text(page, encoding="utf-8")
        print(f"{lang}/index.html")

    # Document pages.
    built = 0
    for page in PAGES:
        if page.get("optional") and not args.with_security:
            continue
        for lang, (repo, rel) in page["src"].items():
            src_path = roots[repo] / rel
            if not src_path.is_file():
                if page.get("optional"):
                    print(f"warning: missing optional source {src_path} — skipped")
                    continue
                # A required document missing means the repository checkout
                # is stale (e.g. the ebuild cloned an old commit): fail loudly
                # instead of deploying an incomplete site.
                sys.exit(
                    f"error: missing required source {src_path} — the site "
                    f"must be complete; make the repository checkouts up to "
                    f"date (the build clones them from GitHub)")
            text = src_path.read_text(encoding="utf-8")
            # CI badges are GitHub-only; the site strips them (see above).
            text = _CI_BADGE_LINE.sub("", text)
            check_source(src_path, text)
            body = MD(text)
            body, headings = add_heading_ids(body)
            toc = build_toc(headings, lang)
            body = remap_links(body, lang)
            html = render_doc_page(templates, lang, page["title"][lang],
                                   f"{page['slug']}.html", body, toc, page)
            (out / lang).mkdir(exist_ok=True)
            (out / lang / f"{page['slug']}.html").write_text(html, encoding="utf-8")
            built += 1
            print(f"{lang}/{page['slug']}.html")

    # The API documentation (Doxygen from the core and the bot builds).
    core_src = doxygen_src(core, required=True)
    for lang in ("en", "ru"):
        install_api(core_src, out, lang, "api")
    bot_src = doxygen_src(bot, required=False)
    if bot_src is not None:
        for lang in ("en", "ru"):
            install_api(bot_src, out, lang, "api-bot")

    print(f"done: {built} pages + 2 indexes + landing + API docs -> {out}")


if __name__ == "__main__":
    main()
# p33r0x.dev

Сайт документации проекта — статический сайт, собираемый из markdown-
исходников соседних репозиториев и вывода Doxygen ядра. Стиль тот же,
что у [p33r0x.io](https://p33r0x.io) (консоль/киберпанк).

## Требования

- python3 с mistune (`dev-python/mistune`);
- настроенная сборка ядра: `cmake --preset dev` (для API-доков скрипт сам
  вызовет `cmake --build build/dev --target doc`).

## Сборка

```sh
./build_site.py                  # результат -> ./site (вне git)
./build_site.py --with-security  # также отрендерить SECURITY.md (аудит)
```

Расположения репозиториев переопределяются: `--core`, `--bot`, `--top`,
`--out`.

## Структура

- `build_site.py` — сборщик: markdown → HTML (mistune, плагины table/
  task-list), id заголовков + оглавление для длинных документов,
  ремап локальных ссылок, копирование Doxygen;
- `templates/` — шаблоны страниц (doc-страница, лендинг);
- `css/`, `js/`, `img/` — тема (из p33r0x.io + стили документации);
- `site/` — собранный сайт (в git не попадает).

Дерево результата:

```
site/
├── index.html   лендинг (RU/EN; при первом визите — язык браузера)
├── ru/          русские доки: план, версионность, i18n, риски, фаза 0,
│                README ядра, README бота + api/ (Doxygen RU)
└── en/          английские доки: README ядра, README бота + api/ (Doxygen EN)
```

PLAN.md, VERSIONING.md, I18N.md, RISKS.md и PHASE0.md существуют только
на русском — английский индекс ссылается на них с пометкой «(RU)».

## Развёртывание

Любой статический хостинг: скопировать `site/` в корень nginx (или
опубликовать через GitHub Pages). Серверной логики нет.

Английская версия: [README.md](README.md).

SPDX-License-Identifier: GPL-3.0-or-later
# DAST Pipeline Demo

Учебное Flask-приложение **Bookshelf** (простое REST API для книг) +
GitHub Actions пайплайн, где **DAST-сканирование обязательно проходит
до сборки** приложения и дополнительно может быть запущено вручную,
независимо от остального пайплайна.

## Структура

```
dast-pipeline-demo/
├── app/
│   └── app.py                    # Flask API — мишень для DAST
├── tests/
│   └── test_app.py               # Unit-тесты (pytest)
├── .github/workflows/
│   ├── ci.yml                    # Главный пайплайн: тесты → DAST → build
│   └── dast.yml                  # Переиспользуемый DAST-workflow
├── .zap/rules.tsv                # Правила/исключения для ZAP
├── Dockerfile
├── requirements.txt
└── requirements-dev.txt
```

## Как устроен пайплайн

### `ci.yml` — основной пайплайн
Запускается на `push`/`pull_request` в `main`, а также **вручную** через
вкладку **Actions → CI Pipeline → Run workflow** (можно выбрать тип
скана: `baseline` или `full`).

Порядок джобов:

1. **unit-tests** — прогон `pytest`
2. **dast** — вызывает `dast.yml` как переиспользуемый workflow.
   Это **гейт**: если ZAP найдёт уязвимости выше порога, джоба падает
   и следующий шаг не выполняется.
3. **build** — собирает Docker-образ приложения. Запускается **только
   если DAST прошёл успешно** (`needs: dast`).

```
unit-tests → dast (gate) → build
```

### `dast.yml` — переиспользуемый DAST-workflow
Отдельный файл, который можно:

- **вызывать из `ci.yml`** (через `uses: ./.github/workflows/dast.yml`) — так он автоматически идёт перед сборкой;
- **запускать самостоятельно, вручную**, независимо от CI — во вкладке **Actions → DAST Scan → Run workflow**, с выбором `baseline`/`full`.

Что делает:
1. Поднимает приложение (`python -m app.app`) внутри раннера.
2. Дожидается готовности (`/health`).
3. Запускает [OWASP ZAP](https://www.zaproxy.org/):
   - `baseline` — быстрый пассивный скан (`zaproxy/action-baseline`);
   - `full` — активный скан с попытками эксплуатации (`zaproxy/action-full-scan`), дольше, но глубже.
4. Загружает отчёты (`report_html.html`, `report_json.json`, `report_md.md`) и лог приложения как артефакты сборки.
5. При `fail_action: true` — падает, если найдены уязвимости, что и делает его гейтом для сборки.

## Локальный запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# приложение
python -m app.app          # http://localhost:5000

# тесты
pytest --cov=app
```

Локально прогнать DAST-скан вручную (нужен Docker):

```bash
docker run -t --network host ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t http://localhost:5000
```

## Как закоммитить в свой GitHub

```bash
git init
git add .
git commit -m "Init: Bookshelf app + DAST-gated CI pipeline"
git branch -M main
git remote add origin https://github.com/<ваш-логин>/dast-pipeline-demo.git
git push -u origin main
```

После пуша во вкладке **Actions**:
- `CI Pipeline` запустится автоматически и покажет цепочку `unit-tests → dast → build`;
- `DAST Scan` можно запустить отдельно в любой момент вручную.

## Возможные доработки

- Добавить SAST (Bandit/Semgrep) и SCA (pip-audit) как дополнительные джобы — по аналогии с DAST
- Публиковать HTML-отчёт ZAP как GitHub Pages
- Настроить понижение серьёзности некоторых предупреждений в `.zap/rules.tsv` вместо полного игнорирования
"# booshelf-dast-demo" 

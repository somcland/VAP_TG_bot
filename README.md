# Парсер постов: Telegram + Instagram (через LiveDune)

Бот по команде `/new` присылает всё, что вышло в источниках с прошлой проверки.
`/since 6h`, `/since 2d`, `/since 18.11 15:00` присылает посты с указанного времени.
Время последней проверки хранится отдельно для каждого источника, поэтому если один упал с ошибкой, в следующий раз он догонит своё.

## 1. Установка

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # заполнить
```

## 2. Telegram

Нужен только токен бота от @BotFather (`BOT_TOKEN`).
Каналы читаются через их публичную веб-версию `t.me/s/<канал>` — без аккаунта и API-ключей.
Ограничение: приватные каналы и каналы с отключённым превью так не читаются — бот покажет по ним ошибку.

## 3. Instagram и MAX

Instagram читается через API LiveDune, логин в Instagram не нужен. В `.env` нужен `LIVEDUNE_API_TOKEN`.
Без токена Instagram-источники просто пропускаются.

Бот находит профиль через `/search` LiveDune (быстрый анализ, в кабинет ничего не добавляется) и берёт его посты.
LiveDune подтягивает посты с задержкой, поэтому бот каждый раз перепроверяет последние 48 часов и помнит, что уже присылал.
Закрытые профили LiveDune не видит — в лог пишется ошибка, остальные источники работают.

Instagram-профиль или канал MAX можно добавить в боте: /settings → «Добавить источник» → ссылка instagram.com/имя или max.ru/имя. MAX-каналы хранятся в `sources.json` как `max:имя`.

## 4. Запуск

```bash
python bot.py
```

### Как сервис на VPS (systemd)

`/etc/systemd/system/astr-parser.service`:

```ini
[Unit]
Description=Astr posts parser bot
After=network-online.target

[Service]
WorkingDirectory=/opt/astr-parser
ExecStart=/opt/astr-parser/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now astr-parser
journalctl -u astr-parser -f
```

## Источники

Стартовый список — в `sources.py` (TELEGRAM и INSTAGRAM), дальше источники хранятся в `sources.json` и меняются в боте. Instagram-источники там записаны как `ig:имя`.

## LiveDune (MCP для Claude Code)

В корне лежит `.mcp.json` — подключение к MCP-серверу LiveDune (только чтение: аккаунты, посты, статистика, stories, черновики автопостинга).
Токен в файл не пишется, он берётся из переменной окружения:

```bash
export LIVEDUNE_API_TOKEN=...   # токен из настроек LiveDune
claude                          # запустить Claude Code в папке проекта
```

Проверка: `/mcp` внутри Claude Code или `claude mcp list`.

Аккаунты ВАП в LiveDune (проект «Машины дела»):

| ID | Площадка | Ссылка |
|---|---|---|
| 2076829 | Telegram | https://t.me/vapastr |
| 3398434 | VK | https://vk.com/club234772383 |
| 3398491 | MAX | ВАП / Астрахань афиша |
| 3525649 | MAX | ВАП / Афиша Астрахань (проект default) |

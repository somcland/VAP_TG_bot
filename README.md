# Парсер постов: Telegram + Instagram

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

## 3. Instagram

Без логина Instagram почти сразу отдаёт 401/429, поэтому нужна сессия. Лучше завести отдельный аккаунт.

```bash
instaloader --login ИМЯ_АККАУНТА     # на своём компе (Mac), не на сервере
```

Instaloader покажет, куда сохранил сессию (обычно `~/.config/instaloader/session-ИМЯ`).
Файл скопировать на сервер и указать в `.env`: `IG_USERNAME` и `IG_SESSION_FILE`.
Если вход просит подтверждение (checkpoint), сначала зайди в этот аккаунт в браузере, подтверди вход и повтори.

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

Список хранится в `sources.py`, это просто usernames.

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

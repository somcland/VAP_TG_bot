# Стартовый список источников. Используется один раз: при первом запуске
# копируется в sources.json, дальше источники меняются в боте (/settings).

TELEGRAM = [
    "kolokolschool_astr",
    "familycafeast",
    "kudapoyti_ast",
    "irbis_30",
    "cosmoosa",
    "qXZFjQKM0NpmMmU6",   # если это приватный инвайт — аккаунт парсера должен быть подписан
    "dvorast",
    "milmax_production30",
    "astr_archaeology",
]

# Instagram читается через LiveDune API (нужен LIVEDUNE_API_TOKEN в .env).
# Добавляется в источники один раз, дальше управляется в боте (/settings).
INSTAGRAM = [
    "bar_purple",
    "sherst.time",
    "kitty_coffee30",
    "piteinyidom",
    "rymochnaya_centralnaya",
    "run8512team",
    "timvlm",
    "lulu.astr",
    "sreda.ast",
    "8512chess",
    "dkbar_ast",
]

# Каналы MAX тоже через LiveDune: (имя из ссылки max.ru/…, название)
MAX = [
    ("id3018315590_gos2", "ТИЦ Астрахань"),
]

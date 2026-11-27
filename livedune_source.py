"""Instagram через LiveDune API: без логина в Instagram, только токен LiveDune.

/search по ссылке на профиль возвращает id аккаунта: числовой, если он есть в кабинете,
или временный UUID «быстрого анализа». Повторный /search заодно освежает данные,
поэтому делаем его на каждом сборе. Потом читаем /accounts/{id}/posts за период.
"""
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import aiohttp

from models import Post

API = "https://api.livedune.com"
# В каком поясе LiveDune отдаёт поле created
LD_TZ = ZoneInfo(os.getenv("LIVEDUNE_TZ", "Europe/Moscow"))

MEDIA = {"reels": "🎬", "video": "🎬", "igtv": "🎬", "carousel": "🖼", "album": "🖼", "image": "📷"}


class LiveDuneError(Exception):
    pass


class LiveDuneInstagram:
    def __init__(self, token: str | None):
        self.token = token
        self.session: aiohttp.ClientSession | None = None

    @property
    def enabled(self) -> bool:
        return bool(self.token)

    async def start(self):
        if self.enabled and not self.session:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40))

    async def stop(self):
        if self.session:
            await self.session.close()
            self.session = None

    async def _get(self, path: str, **params) -> dict:
        if not self.enabled:
            raise LiveDuneError("LIVEDUNE_API_TOKEN не задан")
        await self.start()
        params["access_token"] = self.token
        async with self.session.get(API + path, params=params) as r:
            data = await r.json(content_type=None)
        if r.status != 200 or (isinstance(data, dict) and data.get("error")):
            raise LiveDuneError(f"{path}: {r.status} {data.get('error') if isinstance(data, dict) else data}")
        return data

    async def resolve(self, handle: str) -> str:
        data = await self._get("/search", url=f"https://www.instagram.com/{handle}")
        return str(data["id"])

    async def fetch(self, handle: str, since: datetime) -> list[Post]:
        acc = await self.resolve(handle)
        date_from = (since.astimezone(LD_TZ) - timedelta(days=1)).date().isoformat()
        date_to = (datetime.now(LD_TZ) + timedelta(days=1)).date().isoformat()
        posts: list[Post] = []
        after = None
        for _ in range(10):                         # страховка от бесконечной пагинации
            params = {"date_from": date_from, "date_to": date_to}
            if after:
                params["after"] = after
            data = await self._get(f"/accounts/{acc}/posts", **params)
            items = data.get("response") or []
            for it in items:
                if it.get("deleted"):
                    continue
                try:
                    d = datetime.strptime(it["created"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=LD_TZ)
                except (KeyError, ValueError):
                    continue
                d = d.astimezone(timezone.utc)
                if d <= since:
                    continue
                posts.append(Post(
                    "ig", handle, handle, d, it.get("text") or "",
                    it.get("url") or f"https://www.instagram.com/{handle}/",
                    MEDIA.get(str(it.get("type")).lower(), "📷"),
                    [it["image"]] if it.get("image") else [],
                ))
            after = data.get("after")
            if not items or not after or len(items) < 100:
                break
        # один и тот же пост мог прийти дважды при пагинации
        uniq = {p.url: p for p in posts}
        return sorted(uniq.values(), key=lambda p: p.date)

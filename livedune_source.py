"""Instagram и MAX через LiveDune API: без логинов, только токен LiveDune.

/search по ссылке на профиль возвращает id аккаунта: числовой, если он есть в кабинете,
или временный UUID «быстрого анализа». Повторный /search заодно освежает данные,
поэтому делаем его на каждом сборе. Потом читаем /accounts/{id}/posts за период.
"""
import asyncio
import os
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import aiohttp
from bs4 import BeautifulSoup

from models import Post

API = "https://api.livedune.com"
# В каком поясе LiveDune отдаёт поле created
LD_TZ = ZoneInfo(os.getenv("LIVEDUNE_TZ", "Europe/Moscow"))

URLS = {"ig": "https://www.instagram.com/{}", "max": "https://max.ru/{}"}

# LiveDune часто отдаёт text=None, хотя подпись у поста есть. Тогда берём её из embed-страницы
# Instagram. С «браузерным» User-Agent Instagram отдаёт пустую JS-заглушку, с этим — готовый HTML.
IG_EMBED = "https://www.instagram.com/p/{}/embed/captioned/"
IG_HEADERS = {"User-Agent": "facebookexternalhit/1.1", "Accept-Language": "ru-RU,ru;q=0.9"}
IG_CODE_RE = re.compile(r"instagram\.com/(?:[\w.]+/)?(?:p|reel|reels|tv)/([\w-]+)")

MEDIA = {"reels": "🎬", "video": "🎬", "igtv": "🎬", "carousel": "🖼", "album": "🖼", "image": "📷"}


class LiveDuneError(Exception):
    pass


class LiveDuneSource:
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

    async def ig_caption(self, url: str) -> str:
        m = IG_CODE_RE.search(url or "")
        if not m:
            return ""
        try:
            async with self.session.get(IG_EMBED.format(m.group(1)), headers=IG_HEADERS) as r:
                if r.status != 200:
                    return ""
                html = await r.text()
        except Exception:
            return ""
        cap = BeautifulSoup(html, "html.parser").select_one(".Caption")
        if not cap:
            return ""
        for el in cap.select(".CaptionUsername, .CaptionComments"):
            el.decompose()
        for br in cap.find_all("br"):
            br.replace_with("\n")
        return cap.get_text().strip()

    async def resolve(self, platform: str, handle: str) -> str:
        data = await self._get("/search", url=URLS[platform].format(handle))
        return str(data["id"])

    async def fetch(self, platform: str, handle: str, since: datetime) -> list[Post]:
        acc = await self.resolve(platform, handle)
        today = datetime.now(LD_TZ).date()
        # date_to позже сегодняшнего дня LiveDune отвергает с «Invalid params»
        date_from = min((since.astimezone(LD_TZ) - timedelta(days=1)).date(), today).isoformat()
        date_to = today.isoformat()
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
                    platform, handle, handle, d, it.get("text") or "",
                    it.get("url") or URLS[platform].format(handle),
                    MEDIA.get(str(it.get("type")).lower(), "📷"),
                    [it["image"]] if it.get("image") else [],
                ))
            after = data.get("after")
            if not items or not after or len(items) < 100:
                break
        # один и тот же пост мог прийти дважды при пагинации
        uniq = {p.url: p for p in posts}
        if platform == "ig":
            for p in uniq.values():
                if not p.text.strip():
                    p.text = await self.ig_caption(p.url)
                    await asyncio.sleep(1)
        return sorted(uniq.values(), key=lambda p: p.date)

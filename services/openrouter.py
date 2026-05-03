import asyncio
import logging
import aiohttp
from config import settings

log = logging.getLogger(__name__)

_image_semaphore = asyncio.Semaphore(settings.max_concurrent_tasks)


class OpenRouterService:
    def __init__(self) -> None:
        self._text_headers = {
            "Authorization": f"Bearer {settings.openrouter_api_key_text}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/vibemaster-ai",
            "X-Title": "VibeMaster AI",
        }
        self._image_headers = {
            "Authorization": f"Bearer {settings.openrouter_api_key_image}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/vibemaster-ai",
            "X-Title": "VibeMaster AI",
        }

    async def generate(
        self,
        messages: list[dict],
        model: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        model = model or settings.default_text_model
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        return await self._post_with_retry(
            f"{settings.openrouter_base_url}/chat/completions",
            payload,
            self._text_headers,
            extract=lambda r: r["choices"][0]["message"]["content"],
        )

    async def generate_image(self, prompt: str, model: str | None = None) -> bytes:
        model = model or settings.default_image_model
        payload = {
            "model": model,
            "prompt": prompt,
            "n": 1,
        }
        async with _image_semaphore:
            image_url = await self._post_with_retry(
                f"{settings.openrouter_base_url}/images/generations",
                payload,
                self._image_headers,
                extract=lambda r: r["data"][0]["url"],
            )
            return await self._download(image_url)

    async def _post_with_retry(
        self,
        url: str,
        payload: dict,
        headers: dict,
        extract,
        retries: int = 2,
    ):
        delays = [1, 3]
        last_error: Exception | None = None
        async with aiohttp.ClientSession() as session:
            for attempt in range(retries):
                try:
                    async with session.post(url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                        if resp.status == 429:
                            wait = delays[min(attempt, len(delays) - 1)]
                            log.warning("OpenRouter 429, waiting %ss (attempt %d)", wait, attempt + 1)
                            await asyncio.sleep(wait)
                            continue
                        resp.raise_for_status()
                        data = await resp.json()
                        return extract(data)
                except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                    last_error = e
                    if attempt < retries - 1:
                        await asyncio.sleep(delays[attempt])
                        log.warning("OpenRouter error, retrying: %s", e)
                    else:
                        log.error("OpenRouter failed after %d attempts: %s", retries, e)
        raise RuntimeError(f"OpenRouter недоступен: {last_error}")

    async def _download(self, url: str) -> bytes:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                resp.raise_for_status()
                return await resp.read()


openrouter = OpenRouterService()

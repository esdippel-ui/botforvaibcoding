from services.openrouter import openrouter

ENHANCE_SYSTEM = """Ты эксперт по промптам для генерации изображений (Stable Diffusion, Flux, DALL-E).
Улучши промпт пользователя: добавь стиль, освещение, детализацию, технические параметры.
Верни ТОЛЬКО улучшенный промпт на английском языке. Никаких пояснений, только промпт.
Формат: [subject], [style], [lighting], [details], [technical params]
Пример: "logo for fintech app, minimalist flat design, dark navy blue and gold colors, clean geometric shapes, professional, 8k, vector style, white background, product design"""


async def enhance_image_prompt(user_prompt: str) -> str:
    messages = [
        {"role": "system", "content": ENHANCE_SYSTEM},
        {"role": "user", "content": f"Улучши промпт: {user_prompt}"},
    ]
    enhanced = await openrouter.generate(messages, max_tokens=300, temperature=0.8)
    return enhanced.strip()

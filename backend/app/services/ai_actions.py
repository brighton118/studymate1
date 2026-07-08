from typing import Callable

from app.services.cortex import generate_content


async def generate_note_output(
    note: dict,
    prompt_builder: Callable[[dict], str],
    *,
    temperature: float,
    max_output_tokens: int,
) -> tuple[str, str]:
    prompt = prompt_builder(note)
    response = await generate_content(prompt, temperature=temperature, max_output_tokens=max_output_tokens)
    return prompt, response["text"]

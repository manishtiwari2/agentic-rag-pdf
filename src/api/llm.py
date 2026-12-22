"""Shared client for an OpenAI-compatible inference server."""

from base64 import b64encode
from collections.abc import Callable
from threading import BoundedSemaphore
from time import sleep

from httpx import Timeout, TransportError
from openai import APIConnectionError, APIError, APIStatusError, OpenAI
from openai.types.chat import ChatCompletionContentPartParam

from ..config import GenerationConfig
from ..deadlines import remaining_seconds, run_bounded
from ..errors import GenerationError
from ..generation.prompts import FIGURE_SYSTEM_PROMPT, FIGURE_USER_PROMPT


_IMAGE_TYPES = {b"\x89PNG\r\n\x1a\n": "image/png", b"\xff\xd8\xff": "image/jpeg"}


def _with_image(text: str, image: bytes) -> list[ChatCompletionContentPartParam]:
    mime = next(
        (m for magic, m in _IMAGE_TYPES.items() if image.startswith(magic)), None
    )
    if mime is None:
        raise GenerationError("The image must be a PNG or JPEG file.")
    url = f"data:{mime};base64,{b64encode(image).decode()}"
    return [
        {"type": "text", "text": text},
        {"type": "image_url", "image_url": {"url": url}},
    ]


class RemoteBackend:
    name = "openai-compatible"

    def __init__(self, config: GenerationConfig, base_url: str, key: str) -> None:
        self.config = config
        self.client = OpenAI(base_url=base_url, api_key=key or "local", max_retries=0)
        self._slots = BoundedSemaphore(4)

    def ready(self) -> bool:
        models = self.client.with_options(timeout=3).models.list()
        return any(model.id == self.config.model_id for model in models.data)

    def generate(
        self, system_prompt: str, user_prompt: str, image: bytes | None = None
    ) -> str:
        content = user_prompt if image is None else _with_image(user_prompt, image)
        return run_bounded(
            "Model call",
            self.config.call_timeout_s,
            self._slots,
            lambda: self._generate(system_prompt, content),
        )

    def _generate(
        self,
        system_prompt: str,
        user_content: str | list[ChatCompletionContentPartParam],
    ) -> str:
        for attempt in range(3):
            try:
                remaining = remaining_seconds()
                timeout = Timeout(min(20, remaining), read=remaining)
                stream = self.client.with_options(
                    timeout=timeout
                ).chat.completions.create(
                    model=self.config.model_id,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                    temperature=self.config.temperature,
                    max_tokens=self.config.max_new_tokens,
                    stream=True,
                )
                with stream:
                    parts = []
                    finished = False
                    for chunk in stream:
                        remaining_seconds()
                        if not chunk.choices:
                            continue
                        choice = chunk.choices[0]
                        if choice.delta and choice.delta.content:
                            parts.append(choice.delta.content)
                        if choice.finish_reason in {"stop", "length"}:
                            finished = True
                    if not finished or not parts:
                        raise GenerationError(
                            "The model did not return a complete answer."
                        )
                    return "".join(parts)
            except (APIError, TransportError) as exc:
                retryable = isinstance(exc, (APIConnectionError, TransportError)) or (
                    isinstance(exc, APIStatusError)
                    and (exc.status_code in {408, 429} or exc.status_code >= 500)
                )
                if attempt == 2 or not retryable:
                    raise GenerationError(
                        "The model service could not answer."
                    ) from exc
                sleep(min(0.25 * 2**attempt, remaining_seconds()))
        raise AssertionError("unreachable")


def figure_captioner(backend: RemoteBackend) -> Callable[[bytes], str]:
    """Describe one figure image with the model (DD-104)."""
    return lambda image: backend.generate(
        FIGURE_SYSTEM_PROMPT, FIGURE_USER_PROMPT, image
    )

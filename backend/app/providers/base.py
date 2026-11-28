from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ProviderAnswer:
    text: str
    model_name: str
    provider_mode: str
    generation_ms: int
    device_hint: str = "cpu"


class AnswerProvider(ABC):
    """
    Common answer-provider interface (Step 1.7 / Step 2.5).
    LocalOllamaProvider is the default implementation.
    """

    @property
    @abstractmethod
    def provider_mode(self) -> str:
        pass

    @abstractmethod
    async def is_ready(self) -> bool:
        pass

    @abstractmethod
    async def generate_answer(
        self,
        question: str,
        system_prompt: str | None = None,
        context_passages: list[str] | None = None,
    ) -> ProviderAnswer:
        pass

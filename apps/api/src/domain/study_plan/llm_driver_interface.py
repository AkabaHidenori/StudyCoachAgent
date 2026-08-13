from typing import Protocol

class ILlmDriver(Protocol):

    def generate(self, prompt: str) -> str:
        ...

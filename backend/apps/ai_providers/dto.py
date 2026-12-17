"""Vendor-neutral data transfer objects for AI provider communication."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class AIMessage:
    """Single conversational turn passed to an AI provider."""

    role: str
    content: str


@dataclass(frozen=True, slots=True)
class AIRequest:
    """Normalized generation request independent of vendor SDK shapes."""

    model: str
    messages: list[AIMessage]
    system_prompt: str | None = None
    temperature: float = 0.7
    max_tokens: int = 4096
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class AIUsage:
    """Token accounting reported by an AI provider."""

    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass(frozen=True, slots=True)
class AIResponse:
    """Normalized non-streaming AI response."""

    content: str
    model: str
    provider: str
    stop_reason: str | None
    usage: AIUsage
    latency_ms: int


@dataclass(frozen=True, slots=True)
class AIStreamChunk:
    """Normalized incremental chunk emitted during streaming generation."""

    delta_text: str = ""
    is_final: bool = False
    model: str | None = None
    stop_reason: str | None = None
    usage: AIUsage | None = None


@dataclass(frozen=True, slots=True)
class ModelSpec:
    """Public metadata describing a supported AI model."""

    id: str
    label: str
    provider: str
    max_output_tokens: int
    context_window_tokens: int

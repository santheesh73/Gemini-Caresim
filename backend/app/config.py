import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, cast

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False)


def price(key: str) -> float | None:
    value = os.getenv(key, "")
    return max(0.0, float(value)) if value else None


@dataclass
class Settings:
    mode: Literal["mock", "openai", "gemini"] = field(init=False)
    model: str = field(init=False)
    key: str = field(init=False, repr=False)
    ttl: int = field(default_factory=lambda: max(1, int(os.getenv("CARESIM_TTL_SECONDS", "1800"))))
    origins: list[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv("CARESIM_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(
                ","
            )
            if origin.strip() and origin.strip() != "*"
        ]
    )
    input_price: float | None = field(default_factory=lambda: price("CARESIM_INPUT_USD_PER_MILLION"))
    output_price: float | None = field(default_factory=lambda: price("CARESIM_OUTPUT_USD_PER_MILLION"))

    def __post_init__(self):
        mode = os.getenv("CARESIM_PROVIDER", "mock").lower()
        if mode not in {"mock", "openai", "gemini"}:
            raise ValueError("Unknown CARESIM_PROVIDER")
        self.mode = cast(Literal["mock", "openai", "gemini"], mode)
        self.model = "rule-based-demo" if mode == "mock" else os.getenv("CARESIM_MODEL", "")
        self.key = os.getenv("OPENAI_API_KEY" if mode == "openai" else "GEMINI_API_KEY", "")
        if mode != "mock" and (not self.key or not self.model):
            raise ValueError("Configure a server-side key and CARESIM_MODEL for the selected provider")

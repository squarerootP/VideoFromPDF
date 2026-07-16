from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol


class TextGenerator(Protocol):
    def generate(self, system_prompt: str, user_prompt: str, *, max_new_tokens: int = 1024) -> str:
        ...


def _strip_thinking(text: str) -> str:
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    return text.strip()


@dataclass
class LocalQwenGenerator:
    """Lazy Qwen3 generator for a CUDA Colab runtime."""

    model_id: str = "Qwen/Qwen3-8B"
    use_4bit: bool = True
    max_input_tokens: int = 24_000

    def __post_init__(self) -> None:
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        except ImportError as exc:  # pragma: no cover - depends on optional GPU extra
            raise RuntimeError("Install the GPU extra with: uv pip install --system -e '.[gpu]'") from exc

        self._torch = torch
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_id)
        quantization_config = None
        if self.use_4bit and torch.cuda.is_available():
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_use_double_quant=True,
            )
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_id,
            device_map="auto",
            torch_dtype="auto",
            quantization_config=quantization_config,
        )
        self._model.eval()

    def generate(self, system_prompt: str, user_prompt: str, *, max_new_tokens: int = 1024) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        try:
            prompt = self._tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
        except TypeError:  # compatibility with older Transformers templates
            prompt = self._tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
        inputs = self._tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=self.max_input_tokens,
        ).to(self._model.device)
        output_ids = self._model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=self._tokenizer.eos_token_id,
        )
        generated_ids = output_ids[0][inputs.input_ids.shape[-1] :]
        return _strip_thinking(self._tokenizer.decode(generated_ids, skip_special_tokens=True))


def build_local_generator() -> LocalQwenGenerator:
    return LocalQwenGenerator(model_id=os.getenv("VIDEO_PDF_MODEL_ID", "Qwen/Qwen3-8B"))

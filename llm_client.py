"""LLM client.

Two families of clients are supported:

1. Remote API clients (Groq, OpenAI, HuggingFace router, OpenRouter, and
   the AILS lab's vLLM server on pharos) -- they share an OpenAI-compatible
   REST API, so the same OpenAICompatibleClient base works for all of them.
   Differences are just base_url + API key env var.

2. Local client (LocalTransformersClient) -- loads a HuggingFace model
   directly with `transformers` and runs inference on the local GPU. Designed
   for free-tier GPU environments (Kaggle Notebooks 30h/week T4, Colab,
   ZeroGPU Spaces, or any local CUDA box). Loads the model once and reuses
   it across all calls so the cold-start cost amortises over the full sweep.

Tokens-per-day (TPD) handling for remote clients: when the provider returns
a 429 with "tokens per day" in the message, we DO NOT retry -- that's a
24h rolling limit and retrying just spends more tokens. Instead we raise
TokenBudgetExceeded so the runner can stop cleanly.
"""
from __future__ import annotations

import os
import time
from abc import ABC, abstractmethod
from dataclasses import replace

from openai import OpenAI, RateLimitError, APIError, APIConnectionError, Timeout
from dotenv import load_dotenv

from config import ModelConfig

load_dotenv()


class TokenBudgetExceeded(RuntimeError):
    """Daily token quota gone. Distinct from RateLimitError because TPM
    errors retry; TPD errors abort the session.
    """


def _is_tpd_error(message: str) -> bool:
    low = message.lower()
    return (
        "tokens per day" in low
        or "(tpd)" in low
        or "tpd:" in low
        or "per day" in low
    )


class LLMClient(ABC):
    # Metadata of the most recent generate() call, read by the agent after
    # each call and stored in the run record: prompt/completion tokens and why
    # generation stopped ("stop" or "length"). Bookkeeping only -- it never
    # influences what is sent or how it is sampled. None when unknown.
    last_meta: dict | None = None

    @abstractmethod
    def generate(self, system: str, user: str) -> str:
        ...


class OpenAICompatibleClient(LLMClient):
    """Base class for any provider exposing the OpenAI Chat Completions API."""

    BASE_URL: str | None = None
    API_KEY_ENV_VAR: str = "OPENAI_API_KEY"
    SETUP_HINT: str = "set OPENAI_API_KEY in your .env file"
    # Provider-specific request fields (vLLM's chat_template_kwargs), and the
    # name of the output cap: OpenAI's newer field, or vLLM's max_tokens.
    EXTRA_BODY: dict | None = None
    TOKENS_PARAM: str = "max_completion_tokens"
    # A mixed population (ExperimentConfig.agent_models) sets this on every
    # client of the run, so each call also records the model the server says
    # answered it ("model" in last_meta). Off, the record is as before.
    record_served_model: bool = False
    # Attempts the last answered call took (1 = the first one was answered).
    attempts: int = 0

    def __init__(self, cfg: ModelConfig):
        self.cfg = cfg
        api_key = os.environ.get(self.API_KEY_ENV_VAR)
        if not api_key:
            raise RuntimeError(
                f"{self.API_KEY_ENV_VAR} not set. {self.SETUP_HINT}"
            )
        self.client = OpenAI(api_key=api_key, base_url=self.BASE_URL)
        self.session_tokens: int = 0
        self.session_calls: int = 0

    def _answer(self, choice) -> str:
        """The text of the reply that the agent is given: all of it, except in
        PharosThinkingClient, which sets the thinking apart."""
        return choice.message.content or ""

    def _final(self, err: Exception) -> bool:
        """Whether an error is worth no second attempt. Here none is final;
        PharosThinkingClient, which waits longer, knows some that are."""
        return False

    def generate(self, system: str, user: str) -> str:
        last_err: Exception | None = None
        for attempt in range(self.cfg.max_retries + 1):
            try:
                resp = self.client.chat.completions.create(
                    model=self.cfg.model_id,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    temperature=self.cfg.temperature,
                    **{self.TOKENS_PARAM: self.cfg.max_tokens},
                    **({"extra_body": self.EXTRA_BODY} if self.EXTRA_BODY else {}),
                )
                if resp.usage is not None:
                    self.session_tokens += int(getattr(resp.usage, "total_tokens", 0) or 0)
                self.session_calls += 1
                self.attempts = attempt + 1
                usage = resp.usage
                self.last_meta = {
                    "prompt_tokens": getattr(usage, "prompt_tokens", None) if usage else None,
                    "completion_tokens": getattr(usage, "completion_tokens", None) if usage else None,
                    "finish_reason": resp.choices[0].finish_reason,
                }
                if self.record_served_model:
                    self.last_meta["model"] = getattr(resp, "model", None)
                if self.cfg.request_delay_s > 0:
                    time.sleep(self.cfg.request_delay_s)
                return self._answer(resp.choices[0])

            except RateLimitError as e:
                msg = str(e)
                if _is_tpd_error(msg):
                    raise TokenBudgetExceeded(
                        f"Daily token quota (TPD) exhausted on "
                        f"{self.cfg.provider}:{self.cfg.model_id}. "
                        f"This session burned {self.session_tokens:,} "
                        f"tokens across {self.session_calls} successful "
                        f"calls before the wall.\n"
                        f"  Provider message: {msg}"
                    ) from e
                wait = 4 * (2 ** attempt)
                last_err = e
                print(
                    f"    [rate limit] backing off {wait}s "
                    f"(attempt {attempt + 1}/{self.cfg.max_retries + 1})"
                )
                time.sleep(wait)

            except (APIConnectionError, APIError) as e:
                if self._final(e):
                    raise RuntimeError(f"The server refuses the request: {e}") from e
                wait = 2 * (2 ** attempt)
                last_err = e
                print(
                    f"    [api error] {type(e).__name__}: backing off {wait}s "
                    f"(attempt {attempt + 1}/{self.cfg.max_retries + 1})"
                )
                time.sleep(wait)

        raise RuntimeError(
            f"All {self.cfg.max_retries + 1} attempts failed. Last error: {last_err}"
        )


class GroqClient(OpenAICompatibleClient):
    BASE_URL = "https://api.groq.com/openai/v1"
    API_KEY_ENV_VAR = "GROQ_API_KEY"
    SETUP_HINT = "Sign up at https://console.groq.com and put your key in .env"


class OpenAIClient(OpenAICompatibleClient):
    BASE_URL = None
    API_KEY_ENV_VAR = "OPENAI_API_KEY"
    SETUP_HINT = "Add credits at platform.openai.com/billing and put your key in .env"


class HuggingFaceClient(OpenAICompatibleClient):
    """HF Inference Providers router (paid per-token; $2/mo free for Pro)."""
    BASE_URL = "https://router.huggingface.co/v1"
    API_KEY_ENV_VAR = "HUGGINGFACE_API_KEY"
    SETUP_HINT = (
        "Create an HF API key at https://huggingface.co/settings/tokens "
        "and add HUGGINGFACE_API_KEY=hf_... to your .env file."
    )


class OpenRouterClient(OpenAICompatibleClient):
    BASE_URL = "https://openrouter.ai/api/v1"
    API_KEY_ENV_VAR = "OPENROUTER_API_KEY"
    SETUP_HINT = (
        "Create an API key at https://openrouter.ai/keys "
        "and add OPENROUTER_API_KEY=sk-or-v1-... to your .env file."
    )


class PharosClient(OpenAICompatibleClient):
    """The AILS lab's vLLM server on ICARUS (pharos), OpenAI-compatible.

    The key is the lab's: keep it in .env (git-ignored) as PHAROS_API_KEY,
    never in code or a notebook. Thinking is switched off, as the local client
    does for Qwen3, so a served Qwen3.5 answers under the same protocol as the
    corpus models.
    """
    DEFAULT_BASE_URL = "https://pharos-api.ails.ece.ntua.gr:20000/v1"
    API_KEY_ENV_VAR = "PHAROS_API_KEY"
    SETUP_HINT = ("put PHAROS_API_KEY=<the key the lab gave you> in .env "
                  "(git-ignored); never commit it")
    EXTRA_BODY = {"chat_template_kwargs": {"enable_thinking": False}}
    TOKENS_PARAM = "max_tokens"

    def __init__(self, cfg: ModelConfig):
        self.BASE_URL = os.environ.get("PHAROS_BASE_URL", self.DEFAULT_BASE_URL)
        super().__init__(cfg)


class PharosThinkingClient(PharosClient):
    """The same server and model with the thinking mode on (docs/thinking_plan.md).

    Its requests differ from PharosClient's in the switch and, through the
    runner, in the output cap. What the model thinks is kept apart from what
    it answers: generate() returns the answer alone, so the parser, the
    messages and the history never hold a word of the thinking, and last_meta
    carries it to the record ("thinking", with the field it came in).

    A server with a reasoning parser returns the thinking in a field of its
    own: message.reasoning, or reasoning_content before vLLM renamed it. One
    without a parser leaves it at the head of the content, up to the closing
    </think>; the chat template opens the tag, so the reply holds only the
    close. An answer cut inside the thinking comes back empty: a draft among
    the thoughts is never read as the answer.

    Every failed attempt is counted ("attempts"). The SDK's own silent
    retries are off: if the server dropped long calls, only the short
    thoughts would survive, and nothing in the record would show it.

    A run that dies loses hours, so the client tries for about 8 minutes
    when the server is away (510 s of waiting before the ninth attempt). A
    request the server refuses, such as a cap above its context length, is
    not sent again.
    """
    EXTRA_BODY = {"chat_template_kwargs": {"enable_thinking": True}}
    TIMEOUT = Timeout(1200.0, connect=10.0)
    MAX_RETRIES = 8

    def __init__(self, cfg: ModelConfig):
        super().__init__(replace(cfg, max_retries=max(cfg.max_retries, self.MAX_RETRIES)))
        self.client = self.client.with_options(timeout=self.TIMEOUT, max_retries=0)

    def _final(self, err: Exception) -> bool:
        return getattr(err, "status_code", None) in (400, 401, 403, 404, 422)

    def generate(self, system: str, user: str) -> str:
        t0 = time.time()
        answer = super().generate(system, user)
        self.last_meta.update(attempts=self.attempts, seconds=round(time.time() - t0, 1))
        return answer

    def _answer(self, choice) -> str:
        content = choice.message.content or ""
        thinking, source = None, None
        for name in ("reasoning", "reasoning_content"):
            if getattr(choice.message, name, None):
                thinking, source = getattr(choice.message, name), name
                break
        if thinking is None:
            head, tag, tail = content.partition("</think>")
            if tag:
                thinking, source, content = head, "content", tail
            elif choice.finish_reason == "length":
                thinking, source, content = content, "content", ""
        if thinking is not None:
            thinking = thinking.strip().removeprefix("<think>").strip()
        self.last_meta.update(thinking=thinking or None, thinking_from=source)
        return content


class LocalTransformersClient(LLMClient):
    """Run a HuggingFace model locally via transformers (Kaggle / Colab / GPU box).

    Loads the model once into VRAM with 4-bit quantization (bitsandbytes) so
    8-9B models fit on a 16GB T4 (Kaggle's free tier). Subsequent calls reuse
    the in-memory model -- crucial because loading a 7B model takes 1-3 min.

    Requirements:
        pip install transformers accelerate bitsandbytes
    For gated models (Llama, Gemma) set HUGGINGFACE_API_KEY in env first and
    request access on the model's HF page.
    """

    def __init__(self, cfg: ModelConfig):
        self.cfg = cfg
        self.session_tokens: int = 0
        self.session_calls: int = 0

        # Lazy imports so machines without GPU stack can still use API providers.
        try:
            import torch
            from transformers import (
                AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig,
            )
        except ImportError as e:
            raise RuntimeError(
                "LocalTransformersClient requires transformers, accelerate, "
                "bitsandbytes, and torch. Install with:\n"
                "  pip install -r requirements_local.txt"
            ) from e

        self._torch = torch

        # Use HF token for gated models (Llama, Gemma).
        hf_token = os.environ.get("HUGGINGFACE_API_KEY") or os.environ.get("HF_TOKEN")

        print(f"[local] Loading {cfg.model_id} (1-3 min on first run; downloads cached after)...")

        self.tokenizer = AutoTokenizer.from_pretrained(
            cfg.model_id, token=hf_token, trust_remote_code=True,
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        # 4-bit quantization keeps 8B models inside ~5GB VRAM. If GPU has
        # plenty of memory you can switch to bfloat16 by setting LOCAL_FP16=1.
        use_quant = os.environ.get("LOCAL_FP16") != "1" and torch.cuda.is_available()
        kwargs: dict = {
            "device_map": "auto",
            "token": hf_token,
            "trust_remote_code": True,
        }
        if use_quant:
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
            )
        else:
            # transformers 5.0 renamed `torch_dtype` -> `dtype` (Kaggle's image
            # ships 5.x now). Pick the name the installed version accepts so the
            # fp16 path keeps working on both 4.x and 5.x.
            import transformers as _tf
            _major = int(_tf.__version__.split(".")[0])
            dtype_kwarg = "dtype" if _major >= 5 else "torch_dtype"
            kwargs[dtype_kwarg] = torch.float16 if torch.cuda.is_available() else torch.float32

        self.model = AutoModelForCausalLM.from_pretrained(cfg.model_id, **kwargs)
        self.model.eval()

        device = next(self.model.parameters()).device
        n_params = sum(p.numel() for p in self.model.parameters()) / 1e9
        print(f"[local] Model loaded: {n_params:.1f}B params on {device}, "
              f"{'4-bit quantized' if use_quant else 'fp16'}")
        # Where the layers actually landed. On Kaggle's T4 x2, device_map="auto"
        # may spread one model over both cards, which buys no speed: the line
        # above names only the device of the first weight, so it cannot show
        # that. Printing only; nothing about generation changes.
        # With a single card in view (CUDA_VISIBLE_DEVICES, as in
        # kaggle_clique_sh.ipynb) transformers set no hf_device_map and the line
        # never printed, so it now falls back to where the parameters sit.
        try:
            from collections import Counter
            placed = getattr(self.model, "hf_device_map", None) or {}
            if placed:
                spread, unit = Counter(str(d) for d in placed.values()), "modules"
            else:
                spread = Counter(str(p.device) for p in self.model.parameters())
                unit = "parameter tensors"
            print(f"[local] device map: {dict(spread)} "
                  f"({unit} per device; {torch.cuda.device_count()} GPU visible)")
        except Exception:
            pass

    def generate(self, system: str, user: str) -> str:
        torch = self._torch

        def _merged_messages() -> list[dict]:
            """For tokenizers without a system role (Gemma 2/3), prepend the
            system prompt to the user message."""
            return [{"role": "user", "content": f"{system}\n\n{user}"}]

        def _try_render(messages: list[dict]) -> str:
            # Qwen3 / DeepSeek-R1 / etc. accept enable_thinking=False to
            # skip <think> blocks. Older / non-reasoning tokenizers reject
            # the kwarg with TypeError; we fall back gracefully.
            try:
                return self.tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True,
                    enable_thinking=False,
                )
            except TypeError:
                return self.tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True,
                )

        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        try:
            prompt = _try_render(messages)
        except Exception as e:
            # Gemma chat template raises jinja2.TemplateError("System role not
            # supported"). Some other templates raise ValueError. We catch both
            # and retry with a merged user message.
            if "system role" in str(e).lower() or "system" in str(e).lower():
                prompt = _try_render(_merged_messages())
            else:
                raise
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        prompt_tokens = inputs.input_ids.shape[1]

        with torch.no_grad():
            output = self.model.generate(
                **inputs,
                max_new_tokens=self.cfg.max_tokens,
                temperature=self.cfg.temperature,
                do_sample=self.cfg.temperature > 0,
                pad_token_id=self.tokenizer.eos_token_id,
            )

        # Strip the prompt prefix to get only the generated continuation.
        generated_ids = output[0][prompt_tokens:]
        text = self.tokenizer.decode(generated_ids, skip_special_tokens=True)

        completion_tokens = generated_ids.shape[0]
        self.session_tokens += prompt_tokens + completion_tokens
        self.session_calls += 1
        # "length" = the max_new_tokens cap ended the output before the model
        # did; such an output may have lost its JSON. Read after the fact from
        # the tokens already generated -- nothing about generation changes.
        try:
            eos = self.model.generation_config.eos_token_id
            eos_ids = set(eos if isinstance(eos, (list, tuple)) else [eos])
            eos_ids.add(self.tokenizer.eos_token_id)
            ended_on_eos = completion_tokens > 0 and int(generated_ids[-1]) in eos_ids
            self.last_meta = {
                "prompt_tokens": int(prompt_tokens),
                "completion_tokens": int(completion_tokens),
                "finish_reason": "stop" if ended_on_eos or completion_tokens < self.cfg.max_tokens
                                 else "length",
            }
        except Exception:
            # Bookkeeping must never cost a run.
            self.last_meta = {"prompt_tokens": int(prompt_tokens),
                              "completion_tokens": int(completion_tokens)}

        return text


def make_client(cfg: ModelConfig, thinking: bool = False) -> LLMClient:
    """`thinking` asks for the model's thinking mode (docs/thinking_plan.md),
    which only the pharos client has here; every other call is as before."""
    if thinking:
        if cfg.provider != "pharos":
            raise ValueError(f"no thinking mode for the provider {cfg.provider!r}")
        return PharosThinkingClient(cfg)
    if cfg.provider == "groq":
        return GroqClient(cfg)
    if cfg.provider == "openai":
        return OpenAIClient(cfg)
    if cfg.provider == "huggingface":
        return HuggingFaceClient(cfg)
    if cfg.provider == "openrouter":
        return OpenRouterClient(cfg)
    if cfg.provider == "pharos":
        return PharosClient(cfg)
    if cfg.provider == "local":
        return LocalTransformersClient(cfg)
    raise ValueError(f"Unsupported provider: {cfg.provider}")


def preflight_probe(client: LLMClient, model_id: str, provider: str) -> None:
    """One tiny call to verify the provider+model+key combination works."""
    try:
        out = client.generate(
            system="You are a test responder.",
            user="Reply with the single word OK and nothing else.",
        )
    except TokenBudgetExceeded:
        raise
    except Exception as e:
        msg = str(e)
        low = msg.lower()
        hint = ""
        if "no endpoints found" in low or "data policy" in low:
            hint = (
                "\n\n  Fix: this OpenRouter free model needs you to opt into "
                "the 'Free model publication' data policy at "
                "https://openrouter.ai/settings/privacy."
            )
        elif "rate limit" in low or "quota" in low or "429" in low:
            hint = (
                "\n\n  Fix: daily quota exhausted. Wait, switch to a smaller "
                "model, or use --quick (2 runs x 8 rounds)."
            )
        elif "api key" in low or "401" in low or "unauthorized" in low:
            hint = (
                "\n\n  Fix: API key missing or invalid. Check your .env file."
            )
        elif "gated" in low or "access" in low:
            hint = (
                "\n\n  Fix: the model is gated. Visit its HF page and accept "
                "the license / request access (Meta approval can take 24h)."
            )
        raise RuntimeError(
            f"Preflight probe failed for provider={provider} "
            f"model={model_id}:\n  {msg}{hint}"
        ) from e
    snippet = (out or "")[:30]
    print(f"[preflight] {provider}:{model_id} responded OK -> {snippet!r}")

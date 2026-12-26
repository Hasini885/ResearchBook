"""Lý do lỗi hiện cho người dùng, với nguyên văn lời báo lỗi của từng hãng / máy chủ (#186).

Các câu "nội dung quá dài" chép từ những báo lỗi công khai trên GitHub."""

from __future__ import annotations

import httpx
import pytest
from test_providers import collect, only_error

from app.providers.base import HTTPProvider
from app.providers.custom import CustomOpenAIProvider
from app.providers.openai import OpenAIProvider
from app.providers.openai_compat import (
    CerebrasProvider,
    GroqProvider,
    KimiProvider,
    MiniMaxProvider,
    QwenProvider,
    XAIProvider,
    ZaiProvider,
)

GATEWAY = "gateway"  # cổng tuỳ chỉnh kiểu OpenAI: phía sau có thể là bất kỳ máy chủ nào
KEY = "sk-reasonsSECRETSECRET1"


def provider(cls, response: httpx.Response) -> HTTPProvider:
    p = CustomOpenAIProvider("custom-abc123", "Cổng", KEY, "https://gw.example/v1") if cls == GATEWAY else cls(KEY)
    p.transport = httpx.MockTransport(lambda _request: response)
    return p


def reason(cls, status: int, payload: dict) -> str:
    return only_error(collect(provider(cls, httpx.Response(status, json=payload)))).error.code


@pytest.mark.parametrize("cls,status,error", [
    (OpenAIProvider, 400, {"code": "context_length_exceeded", "message": "This model's maximum context length is 128000 tokens."}),
    (GATEWAY, 400, {"code": "context_length_exceeded", "message": "Please reduce the length of the messages or completion."}),
    (CerebrasProvider, 400, {"message": "Please reduce the length of the messages or completion. Current length is 70000 while limit is 65536"}),
    (KimiProvider, 400, {"message": "Your request exceeded model token limit: 262144 (requested: 314899)"}),
    (QwenProvider, 400, {"code": "invalid_parameter_error", "message": "<400> InternalError.Algo.InvalidParameter: Range of input length should be [1, 202745]"}),
    (XAIProvider, 400, {"code": "invalid-argument", "message": "This model's maximum prompt length is 500000 but the request contains 2516769 tokens."}),
    (ZaiProvider, 400, {"message": "tokens in request more than max tokens allowed"}),
    (GATEWAY, 400, {"code": "1261", "message": "Prompt exceeds max length"}),
    (GATEWAY, 400, {"message": "prompt is too long: 1050028 tokens > 1048576 maximum"}),  # Anthropic
    (GATEWAY, 400, {"message": "input length and `max_tokens` exceed context limit: 196042 + 21333 > 200000, decrease input length or `max_tokens` and try again"}),  # Anthropic
    (GATEWAY, 400, {"message": "Input is too long for requested model."}),  # Bedrock
    (GATEWAY, 400, {"message": "The input token count (1200000) exceeds the maximum number of tokens allowed (1048576)."}),  # Gemini
    (GATEWAY, 400, {"message": "Requested input length 600010 exceeds maximum input length 131071"}),  # DeepInfra
    (GATEWAY, 400, {"code": "model_max_prompt_tokens_exceeded", "message": "prompt token count of 174837 exceeds the limit of 168000"}),  # Copilot
    (GATEWAY, 400, {"type": "exceed_context_size_error", "message": "request (16605 tokens) exceeds the available context size (4096 tokens), try increasing it"}),  # llama.cpp
    (GATEWAY, 500, {"message": "Context size has been exceeded"}),  # llama.cpp
    (GATEWAY, 400, {"message": "prompt too long; exceeded max context length by 668997 tokens"}),  # Ollama
    (GATEWAY, 400, "The number of tokens to keep from the initial prompt is greater than the context length."),  # LM Studio
    (GATEWAY, 400, "Trying to keep the first 15857 tokens when context the overflows."),  # LM Studio
    (GATEWAY, 400, {"message": "The decoder prompt (length 40000) is longer than the maximum model length of 32768."}),  # vLLM
    (GATEWAY, 400, {"message": "Input length (6001 tokens) exceeds the maximum allowed length (4089 tokens)."}),  # SGLang
    (GATEWAY, 422, {"message": "Input validation error: `inputs` tokens + `max_new_tokens` must be <= 32768. Given: 40000 `inputs` tokens and 1000 `max_new_tokens`"}),  # TGI
    (GATEWAY, 422, {"message": "Input validation error: `inputs` must have less than 32000 tokens. Given: 40000"}),  # TGI
])
def test_content_too_long(cls, status, error):
    assert reason(cls, status, {"error": error}) == "context_too_long"


def test_minimax_content_too_long_with_http_200():
    payload = {"base_resp": {"status_code": 2013, "status_msg": "invalid params, context window exceeds limit (2013)"}}
    assert reason(MiniMaxProvider, 200, payload) == "context_too_long"
    payload["base_resp"]["status_msg"] = "invalid params"
    assert reason(MiniMaxProvider, 200, payload) == "bad_request"


@pytest.mark.parametrize("cls,status,message", [
    (OpenAIProvider, 429, "Request too large for gpt-4o on tokens per min (TPM): Limit 30000, Requested 45123."),
    (GATEWAY, 429, "Request too large for gpt-4o on tokens per min (TPM): Limit 30000, Requested 45123."),
    (GroqProvider, 429, "Request too large for model `openai/gpt-oss-20b` on tokens per minute (TPM): Limit 8000, Requested 30074"),
])
def test_one_request_above_the_plan_limit(cls, status, message):
    error = {"message": message, "type": "tokens", "code": "rate_limit_exceeded"}
    assert reason(cls, status, {"error": error}) == "too_large_for_plan"


@pytest.mark.parametrize("status,error,code", [
    (403, {"message": "Token has insufficient permissions"}, "permission"),
    (403, {"message": "user quota is not enough", "code": "insufficient_user_quota"}, "quota"),
    (429, {"message": "You exceeded your current quota, please check your plan and billing details.", "code": "insufficient_quota"}, "quota"),
    (400, {"message": "Insufficient Balance"}, "quota"),
    (402, {"message": "This request requires more credits, or fewer max_tokens."}, "quota"),
    # Có nhắc tới token hoặc giới hạn, nhưng không phải nội dung quá dài.
    (429, {"message": "Rate limit reached for gpt-4o on tokens per min (TPM): Limit 200000, Used 195977, Requested 4450.", "code": "rate_limit_exceeded"}, "rate_limit"),
    (429, {"message": "Too many tokens, please wait before trying again."}, "rate_limit"),
    (400, {"message": "max_tokens is too large: 131072. This model supports at most 128000 completion tokens, whereas you provided 131072."}, "bad_request"),
    (422, {"message": "Input validation error: `max_new_tokens` must be <= 1024. Given: 1321"}, "bad_request"),
])
def test_other_reasons_from_a_gateway(status, error, code):
    assert reason(GATEWAY, status, {"error": error}) == code

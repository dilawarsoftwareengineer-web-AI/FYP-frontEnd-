# AI assistant

Source: `backend/app/assistant/`. **Not trained or fine-tuned by this project.**

| Item | Value |
|---|---|
| Model | Qwen2.5-0.5B-Instruct, GGUF, Q4_K_M quantisation (`models/assistant.gguf`, about 491 MB) |
| Runtime | llama.cpp server, OpenAI-compatible API, context 2048, 4 threads |
| Training data | the publisher's; none from this project |
| Alternatives | any OpenAI-compatible server or the Anthropic API, by environment variables |

## Request flow
Redact CNIC, email, card, IBAN and phone patterns; reject known prompt-injection phrasings; build an allow-listed context (no CNIC, owner name, email or documents; last five financial years); send a fixed system prompt of platform facts; return the answer with a disclaimer. Nothing is stored and there is no conversation memory.

## Evaluation
Integration and safeguard tests only; answer quality was not measured. In the live run two of three questions exceeded the 10 second limit and one answered in 7.6 s.

## Limitations
A small model gives weak answers and can misstate facts; the filters are pattern based.

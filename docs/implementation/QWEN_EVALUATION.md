# Live run of the local vision model (29 December 2026)

Model `Qwen2-VL-2B-Instruct-Q4_K_M` with `mmproj-Qwen2-VL-2B-Instruct-Q8_0` (Apache-2.0, from
`ggml-org/Qwen2-VL-2B-Instruct-GGUF`), served by llama.cpp on the project PC: 2 threads, no GPU, a 2.2 GB
memory limit, while the application's own containers were also running. 19 invented pages. **This is not a
measure of accuracy on real documents.**

## Result

| Vision model | Pages |
|---|---|
| Answered, with the true type | 0 of 19 |
| Answered, with a wrong type | 5 |
| Timed out after 600 s, or cut off by the crash | 9 |
| Never reached: the server had already been killed | 5 |

The server was killed for exceeding its memory limit (exit 137, `OOMKilled=true`) after about 105 minutes.
Time per page was 77 to 561 s for the answered pages. All 14 failures came back to the application as
"unavailable", which it records without approving or rejecting anything.

**Conclusion:** leave `QWEN_MODE=off` on this hardware. The OCR rules take 1 to 5 s per page and never
accepted a wrong slot as the requested type. A fair trial of a vision model needs more memory, preferably a
GPU, and probably a larger model. llama.cpp also warned that Qwen-VL works best with at least 1024 image
tokens; this run capped pages at 1024 (`--image-max-tokens`) and set no minimum. No prompt or setting was
tuned to these invented pages.

## OCR rules on the same pages

- Right slot wrongly called another type: 0 of 17
- Wrong slot caught: 9 of 17
- Wrong slot accepted as the requested type: 0 of 17

The pages not counted as caught were "cannot tell": only one sign of the other type was found, and the rules
need two.

## Every page

| file | truth | rules_named | right_slot | wrong_slot | ocr_seconds | model | model_seconds |
|---|---|---|---|---|---|---|---|
| demo_bank_statement.png | bank_statement | bank_statement | True | False | 3.2 | FINANCIAL_STATEMENT | 277.8 |
| demo_certificate_lookalike_qr.png | registration_certificate | registration_certificate | True | False | 2.7 | CNIC_FRONT | 249.7 |
| demo_blank.png | blank | None | None | None | 1.4 | UNRELATED_IMAGE | 238.8 |
| SYNTHETIC_cnic_clean_png.png | cnic_front | cnic_front | True | False | 2.4 | UNRELATED_IMAGE | 561.0 |
| SYNTHETIC_cnic_lowres_png.png | cnic_front | cnic_front | True | False | 1.4 | UNKNOWN | 76.7 |
| SYNTHETIC_cnic_noisy_rotated_jpeg.jpg | cnic_front | cnic_front | True | False | 2.4 | unavailable: ReadTimeout | 600.9 |
| SYNTHETIC_cnic_pdf.pdf | cnic_front | cnic_front | True | False | 3.3 | unavailable: ReadTimeout | 600.2 |
| SYNTHETIC_registration_clean_png.png | registration_certificate | registration_certificate | True | None | 3.4 | unavailable: ReadTimeout | 600.1 |
| SYNTHETIC_registration_lowres_png.png | registration_certificate | registration_certificate | True | None | 1.5 | unavailable: ReadTimeout | 600.2 |
| SYNTHETIC_registration_noisy_rotated_jpeg.jpg | registration_certificate | registration_certificate | True | None | 3.6 | unavailable: ReadTimeout | 600.4 |
| SYNTHETIC_registration_pdf.pdf | registration_certificate | registration_certificate | True | None | 3.5 | unavailable: ReadTimeout | 600.1 |
| SYNTHETIC_tax_clean_png.png | ntn_certificate | ntn_certificate | True | None | 3.6 | unavailable: ReadTimeout | 600.1 |
| SYNTHETIC_tax_lowres_png.png | ntn_certificate | ntn_certificate | True | None | 1.9 | unavailable: ReadTimeout | 600.1 |
| SYNTHETIC_tax_noisy_rotated_jpeg.jpg | ntn_certificate | ntn_certificate | True | None | 5.3 | unavailable: RemoteProtocolError | 224.4 |
| SYNTHETIC_tax_pdf.pdf | ntn_certificate | ntn_certificate | True | None | 2.6 | unavailable: ConnectError | 4.2 |
| utility_bill.png | utility_bill | utility_bill | True | False | 2.6 | unavailable: ConnectError | 4.0 |
| tax_return.png | tax_return | tax_return | True | False | 1.2 | unavailable: ConnectError | 4.0 |
| bank_certificate.png | bank_certificate | bank_certificate | True | False | 1.2 | unavailable: ConnectError | 4.0 |
| scene.png | unrelated_image | None | None | None | 0.8 | unavailable: ConnectError | 4.0 |

## Repeating it

Copy the two model files into a Docker volume (loading the projector from a Windows bind mount failed):

```bash
docker network create vbvision-net
docker volume create vbvision-models
docker run --rm -u 0 -v "$PWD/models:/src:ro" -v vbvision-models:/models alpine sh -c "cp /src/*Qwen2-VL* /models/"
docker run -d --name vbvision --network vbvision-net --memory 2200m --memory-swap 4g -v vbvision-models:/models \
  ghcr.io/ggml-org/llama.cpp:server -m /models/Qwen2-VL-2B-Instruct-Q4_K_M.gguf \
  --mmproj /models/mmproj-Qwen2-VL-2B-Instruct-Q8_0.gguf --host 0.0.0.0 --port 8080 \
  -c 4096 -t 2 --parallel 1 --image-max-tokens 1024
```

Then run `python -m scripts.evaluate_documents OUT.md` in the backend image on the same network, with
`MONGO_URL` (any valid address), `QWEN_MODE=local`, `QWEN_BASE_URL=http://vbvision:8080/v1`, `QWEN_VISION_MODEL=Qwen2-VL-2B-Instruct-Q4_K_M`,
`QWEN_TIMEOUT_SECONDS=600` and `QWEN_MAX_RETRIES=0`.

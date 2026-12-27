# Model baseline (§3.1)

Recorded 2026-12-27, before any assistant change. Re-run the two commands and compare: any
difference means a model file changed.

## Prediction and research artifacts

Command: `sha256sum $(git ls-files backend/ml/artifacts)`

```
46fd45682a11026e19cca229ab8c3c1fd434adc4da8299a6c414fa3f84f39cc8 *backend/ml/artifacts/comparison_v1.json
ec82d4095ac76fa26563c43623cc36f43b688472a696e3db94b413d3e78acb57 *backend/ml/artifacts/evaluation_v1.json
b32a064a35813d001dc58cc07fc0f1d286957afc0b96d0ddfca778c1cdb56709 *backend/ml/artifacts/funding_model_v1.joblib
bd0effcc3b88cf982953a16b949915841d93804a95ea5b422dbf391a096c28e1 *backend/ml/artifacts/funding_model_v1.metrics.json
aedc3ef27b336ac43ec2bc8e89a70d7e595c33f7537145c9bd1f6d177576b1f4 *backend/ml/artifacts/funding_model_v2.joblib
69b348eb0d85ee7663bd7a33ac08bde11b0dbdcb2b453d1ba199eccd66b0cd28 *backend/ml/artifacts/funding_model_v2.metrics.json
6c63c433af5a862be07d4e36a1657bd9a34c78203eab57d8922a6b96f93cfde7 *backend/ml/artifacts/v3/business_credibility/config.json
99c1a088934bd3a16fa3d5ac8d02f7e4311b3f5582546c46cc7fafeabe8311a5 *backend/ml/artifacts/v3/business_credibility/metrics.json
ea991f7b568e58953102c543ce0f09f99c7013acb11bcb3105e8108b43d482e0 *backend/ml/artifacts/v3/business_credibility/model.joblib
01050a35de7a4b42812ddcacb7e880f60ea73fb32442e2cec567a4c7caee1c86 *backend/ml/artifacts/v3/document_intelligence/config.json
522d62371c22f4713ecaa7bb745b1ca2a61cbf17f6a0c5c372d56bfb6969cf6f *backend/ml/artifacts/v3/document_intelligence/evaluation.json
2865ce81cf1805773aefd8b5e5585c99bb6372c6a1a43e51043f583c541691c6 *backend/ml/artifacts/v3/funding_prediction/status.json
20ea54e879816179710a77ca513ce2459c3a58ea99bf96e43e48749b2321baaf *backend/ml/artifacts/v3/manifest.json
```

## Assistant model (effective, read from the running container)

Command: `docker exec venturebridge-llm-1 sha256sum /models/qwen2.5-1.5b-instruct-q4_k_m.gguf`

Runtime: llama.cpp server build 13709 (4d2408eae), `-c 2048 -t 4 --parallel 1`.
The folder also holds `assistant.gguf`, which the server does not load.

```
6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e  /models/qwen2.5-1.5b-instruct-q4_k_m.gguf
74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db  /models/assistant.gguf
```

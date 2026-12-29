"""The research-data check notices a changed file and a company in two parts of the split."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("reconcile", ROOT / "ml_pakistan/reconcile.py")
reconcile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reconcile)


def _write(path: Path, text: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode())
    return hashlib.sha256(text.encode()).hexdigest()


def test_changed_file_and_leaked_company_are_reported(tmp_path, monkeypatch):
    repo, data = tmp_path / "repo", tmp_path / "data_root"
    listed = _write(data / "data/raw/a/one.csv", "original")
    model = _write(data / "backend/ml/artifacts/v3/business_credibility/model.joblib", "model")
    _write(data / "data/processed/financial_data/business_credibility.csv", "symbol,split\nAAA,train\nAAA,test\nBBB,validation\n")
    _write(repo / "data/manifests/pakistan_datasets.json", json.dumps({"files": [{"path": "data/raw/a/one.csv", "sha256": listed}]}))
    _write(repo / "data/manifests/research_downloads.json", "[]")
    _write(repo / "data/metadata/source_information/opendoors_manifest.csv", "symbol,year,sha256\n")
    folder = repo / "backend/ml/artifacts/v3/business_credibility"
    _write(folder / "config.json", json.dumps({"file": "model.joblib", "sha256": model}))
    one = {"company_years": 1, "companies": 1}
    _write(folder / "metrics.json", json.dumps({"data": {"splits": {"train": one, "test": one, "validation": one}}}))
    monkeypatch.setattr(reconcile, "REPO", repo)

    clean = reconcile.reconcile(data)
    assert clean["missing_or_changed"] == [] and clean["model_file_matches_config"]
    assert clean["companies_in_two_parts"] == ["AAA"]
    _write(data / "data/raw/a/one.csv", "edited")
    assert reconcile.reconcile(data)["missing_or_changed"] == ["data/raw/a/one.csv"]

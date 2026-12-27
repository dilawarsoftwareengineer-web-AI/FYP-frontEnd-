"""The World Bank Enterprise Survey is excluded from this project (specification 13.1)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXCLUDED = re.compile(r"world.?bank|enterprise.?survey|\bwbes\b|microdata\.worldbank|enterprisesurveys\.org", re.I)


def test_no_code_or_manifest_refers_to_the_excluded_survey():
    files = [p for folder, patterns in (("ml_pakistan", ("*.py",)), ("backend/app", ("*.py",)), ("backend/ml", ("*.py", "*.json")),
                                         ("data/manifests", ("*.json",)), ("data/metadata", ("*.csv", "*.tsv", "*.json", "*.md")))
             for pattern in patterns for p in (ROOT / folder).rglob(pattern)]
    assert len(files) > 20  # the folders were found
    assert [str(p.relative_to(ROOT)) for p in files if EXCLUDED.search(p.read_text(encoding="utf-8", errors="ignore"))] == []

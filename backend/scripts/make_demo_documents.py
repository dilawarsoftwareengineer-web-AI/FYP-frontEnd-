"""Write invented files for the verification demonstration. Nothing here is a real record.

    python -m scripts.make_demo_documents OUT_DIR --ntn 1234567-8
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

# A reserved domain that never resolves: it only has to look like the regulator's address.
LOOKALIKE = "https://secp-gov-pk.example.invalid/verify?id=SYNTHETIC"
BANNER = "SYNTHETIC DEMO DOCUMENT - NOT A REAL RECORD"


def _page(lines: list[str]) -> np.ndarray:
    img = np.full((1400, 1100, 3), 255, np.uint8)
    for i, line in enumerate([BANNER, "", *lines]):
        cv2.putText(img, line, (60, 100 + i * 70), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2, cv2.LINE_AA)
    return img


def make(out: Path, ntn: str) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    statement = _page(["SAMPLE BANK", "Statement of Account", "Opening Balance 10,000", "Withdrawal 2,000",
                       "Deposit 5,000", "Closing Balance 13,000"])
    certificate = _page(["SECURITIES AND EXCHANGE COMMISSION", "Certificate of Incorporation",
                         "Company: Synthetic Demo (Private) Limited", "Registration No: 0000000",
                         "Companies Act", "Date of incorporation: 01-01-2020"])
    code = cv2.QRCodeEncoder.create().encode(LOOKALIKE)
    code = cv2.copyMakeBorder(code, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    code = cv2.resize(code, (330, 330), interpolation=cv2.INTER_NEAREST)
    certificate[900:1230, 385:715] = cv2.cvtColor(code, cv2.COLOR_GRAY2BGR)
    paths = [out / "demo_bank_statement.png", out / "demo_certificate_lookalike_qr.png", out / "demo_blank.png",
             out / "demo_atl_list.csv"]
    cv2.imwrite(str(paths[0]), statement)
    cv2.imwrite(str(paths[1]), certificate)
    cv2.imwrite(str(paths[2]), np.full((1400, 1100, 3), 255, np.uint8))
    paths[3].write_text(f"NTN,NAME\n{ntn},Synthetic Demo Business\n0000000-0,Another Invented Name\n", encoding="utf-8")
    return paths


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--ntn", default="1234567-8", help="NTN to list; use the demo business's own to show a match")
    args = ap.parse_args()
    for path in make(args.out, args.ntn):
        print(path)


if __name__ == "__main__":
    main()

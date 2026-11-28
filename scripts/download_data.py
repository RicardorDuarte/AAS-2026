import argparse
import csv
import hashlib
import shutil
import tempfile
from collections import Counter
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

SOURCE = (
    "https://data.mendeley.com/public-files/datasets/shwpxscxy2/files/"
    "efc8e181-6ed0-41c5-960c-ed1377367b24/file_downloaded"
)
MIRROR = (
    "https://raw.githubusercontent.com/elaaatif/DATA-MINING-PhiUSIIL-Phishing-URL/"
    "main/PhiUSIIL_Phishing_URL_Dataset.csv"
)
SHA256 = "a236549cd369cd80bd478ff8e1779cbf44c58d5c3f79f7a51a1adbed7d06d1c6"
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "urls.csv"
LABELS = {"0": 1, "1": 0}  # Na origem, 0 representa phishing.


def valid_digest(source):
    with source.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == SHA256


def prepare(source):
    if not valid_digest(source):
        raise ValueError("O SHA-256 do CSV difere do publicado pelos autores.")

    samples = {}
    conflicts = set()
    repeated = invalid = 0
    raw = Counter()
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            label = LABELS[row["label"]]
            raw[label] += 1
            url = row["URL"].strip()
            try:
                parts = urlsplit(url)
                valid = parts.scheme in {"https", "http"} and bool(parts.hostname)
            except ValueError:
                valid = False
            if not valid:
                invalid += 1
            elif url in samples:
                repeated += 1
                if samples[url] != label:
                    conflicts.add(url)
            else:
                samples[url] = label

    counts = Counter()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as work:
        target = Path(work) / "urls.csv"
        with target.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["url", "label"])
            for url, label in samples.items():
                if url not in conflicts:
                    writer.writerow([url, label])
                    counts[label] += 1
        target.replace(OUTPUT)
    print(f"Origem: {sum(raw.values())} linhas. URLs inválidos: {invalid}.")
    print(f"Ocorrências repetidas: {repeated}. URLs com rótulos contraditórios: {len(conflicts)}.")
    print(f"{OUTPUT}: {counts[0]} legítimos, {counts[1]} phishing.")


def main():
    parser = argparse.ArgumentParser(description="Preparar dados lexicais a partir do PhiUSIIL v2.")
    parser.add_argument("--csv", type=Path, help="Usar o CSV original já descarregado.")
    args = parser.parse_args()
    if args.csv:
        prepare(args.csv)
        return
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "original.csv"
        try:
            request = Request(SOURCE, headers={"User-Agent": "AAS-Phishing-Project/1.0"})
            with urlopen(request, timeout=90) as response, source.open("wb") as destination:
                shutil.copyfileobj(response, destination)
            original_ok = valid_digest(source)
        except (URLError, TimeoutError):
            original_ok = False
        if not original_ok:
            print("A obter a copia alternativa e a verificar o SHA-256 dos autores.")
            with urlopen(MIRROR, timeout=90) as response, source.open("wb") as destination:
                for line in response:
                    # O espelho Git usa LF. Repor CRLF do original antes de validar.
                    if line.endswith(b"\n"):
                        line = line[:-1].removesuffix(b"\r") + b"\r\n"
                    destination.write(line)
        prepare(source)


if __name__ == "__main__":
    main()

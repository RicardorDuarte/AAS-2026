"""CLI de classificação lexical."""
import argparse
import csv
import sys

import joblib

from .features import MODEL, parse


def classify(model, url):
    features, *_ = parse(url)
    score = model["estimator"].predict_proba([features])[0, 1]
    return "PHISHING" if score >= model["threshold"] else "LEGITIMO"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--url")
    mode.add_argument("--file", help="CSV de entrada com coluna url; saída CSV no terminal.")
    args = parser.parse_args()
    if not MODEL.exists():
        parser.error("Modelo em falta. Executa python -m src.train.")
    model = joblib.load(MODEL)
    if args.url is not None:
        try:
            print(classify(model, args.url))
        except ValueError as exc:
            parser.error(str(exc))
        return
    try:
        with open(args.file, encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if "url" not in (reader.fieldnames or ()):
                parser.error("O CSV precisa da coluna url.")
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["url", "classificacao"])
            for row in reader:
                url = row["url"] or ""
                try:
                    label = classify(model, url)
                except ValueError:
                    label = "INVALIDO"
                writer.writerow([url, label])
    except OSError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
"""Treinar e avaliar o detetor. Executar com python -m src.train."""
import csv
import hashlib
import json
from time import perf_counter

import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from .app import classify
from .evaluate import choose_threshold, metrics, plot_matrix
from .features import MODEL, NAMES, ROOT, parse

SEED = 42


def partition(group):
    digest = hashlib.sha256(f"{SEED}:{group}".encode()).digest()
    bucket = int.from_bytes(digest[:8], "big") % 100
    if bucket < 70:
        return "treino"
    return "validacao" if bucket < 85 else "teste"


def load_data():
    urls, labels, features, groups, depths, matched = [], [], [], [], [], []
    with (ROOT / "data/urls.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            x, group, depth, control = parse(row["url"])
            urls.append(row["url"])
            labels.append(int(row["label"]))
            features.append(x)
            groups.append(group)
            depths.append(depth)
            matched.append(control)
    reserved = {g for g, d in zip(groups, depths) if d >= 2}
    assigned = [("robustez" if d >= 2 else "excluido") if g in reserved
                else partition(g) for g, d in zip(groups, depths)]
    names = ("treino", "validacao", "teste", "robustez", "excluido")
    assigned = np.asarray(assigned)
    ids = {name: np.flatnonzero(assigned == name) for name in names}
    used = set()
    summary = {}
    y = np.asarray(labels)
    for name, ix in ids.items():
        domain_set = {groups[i] for i in ix}
        if name != "excluido":
            if used & domain_set:
                raise ValueError("Sobreposição de domínios entre partições.")
            used.update(domain_set)
        summary[name] = {"legitimos": int((y[ix] == 0).sum()),
                         "phishing": int(y[ix].sum()), "dominios": len(domain_set)}
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    with (results / "dominios.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["dominio", "particao"])
        for group in sorted(set(groups)):
            writer.writerow([group, "robustez" if group in reserved else partition(group)])
    return urls, np.asarray(features), y, ids, np.asarray(matched), summary


def main():
    start = perf_counter()
    urls, x, y, ids, control, summary = load_data()
    train, val, test = (ids[k] for k in ("treino", "validacao", "teste"))
    models = {
        "Maioria": DummyClassifier(strategy="most_frequent"),
        "Logística": make_pipeline(StandardScaler(),
                                   LogisticRegression(max_iter=1000, random_state=SEED)),
        "Árvore": DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, random_state=SEED),
    }
    validation = {}
    thresholds = {"Maioria": 0.5}
    for name, model in models.items():
        model.fit(x[train], y[train])
        if name != "Maioria":
            thresholds[name] = choose_threshold(model, x[val], y[val])
        validation[name] = metrics(model, x[val], y[val], thresholds[name])
    chosen = max(("Logística", "Árvore"),
                 key=lambda k: (validation[k]["f1"], -validation[k]["fn"]))
    model = models[chosen]
    tests = {n: metrics(m, x[test], y[test], thresholds[n]) for n, m in models.items()}
    cuts = {"subdominios": ids["robustez"], "https_raiz": test[control[test]]}
    shifts = {name: metrics(model, x[ix], y[ix], thresholds[chosen]) for name, ix in cuts.items()}

    errors = {}
    predictions = model.predict_proba(x[test])[:, 1] >= thresholds[chosen]
    for kind, actual in (("FP", 0), ("FN", 1)):
        rows = test[(y[test] == actual) & (predictions != actual)]
        if len(rows):
            i = int(rows[0])
            errors[kind] = {"registo_csv": i + 1, "caracteristicas": dict(zip(NAMES, x[i]))}

    MODEL.parent.mkdir(exist_ok=True)
    detector = {"estimator": model, "threshold": thresholds[chosen]}
    joblib.dump(detector, MODEL)
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    with (results / "teste.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["modelo", *tests[chosen]])
        writer.writeheader()
        for name, scores in tests.items():
            writer.writerow({"modelo": name, **scores})
    plot_matrix(tests[chosen], results / "matriz.png")
    batch = np.random.default_rng(SEED).choice(test, size=min(1000, len(test)), replace=False)
    classify(detector, urls[batch[0]])
    elapsed = []
    for _ in range(3):
        before = perf_counter()
        for i in batch:
            classify(detector, urls[i])
        elapsed.append(1000 * (perf_counter() - before) / len(batch))
    report = {"seed": SEED, "particoes": summary, "validacao": validation, "escolhido": chosen,
              "limiares": thresholds, "teste": tests, "experiencias": shifts, "erros": errors,
              "bytes_modelo": MODEL.stat().st_size, "latencia_ms": elapsed,
              "segundos_execucao": perf_counter() - start}
    with (results / "metrics.json").open("w", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"Modelo: {chosen}. Resultados em {results}.")


if __name__ == "__main__":
    main()
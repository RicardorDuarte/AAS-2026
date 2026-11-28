import numpy as np
from sklearn.metrics import precision_recall_curve
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score)


def choose_threshold(model, x, y):
    scores = model.predict_proba(x)[:, 1]
    precision, recall, thresholds = precision_recall_curve(y, scores)
    p, r = precision[:-1], recall[:-1]
    f1 = 2 * p * r / np.maximum(p + r, 1e-15)
    # Os limiares crescem. Em empate, o primeiro conserva maior recall.
    return float(thresholds[np.argmax(f1)])


def metrics(model, x, y, threshold):
    prob = model.predict_proba(x)[:, 1]
    pred = prob >= threshold
    tn, fp, fn, tp = map(int, confusion_matrix(y, pred, labels=[0, 1]).ravel())
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp,
            "precisao": float(precision_score(y, pred, zero_division=0)),
            "recall": float(recall_score(y, pred, zero_division=0)),
            "f1": float(f1_score(y, pred, zero_division=0)),
            "ap": float(average_precision_score(y, prob)), "fpr": fp / (fp + tn)}


def plot_matrix(data, path):
    matrix = [[data["tn"], data["fp"]], [data["fn"], data["tp"]]]
    fig = Figure(figsize=(4.8, 3.8), layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    ax.imshow(matrix, cmap="Blues", vmin=0)
    ax.set(xticks=[0, 1], xticklabels=["Legítimo", "Phishing"],
           yticks=[0, 1], yticklabels=["Legítimo", "Phishing"],
           xlabel="Previsão", ylabel="Classe real", title="Matriz de confusão · teste principal")
    largest = max(max(row) for row in matrix)
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            ax.text(j, i, f"{value:,}".replace(",", " "), ha="center", va="center",
                    fontsize=15, color="white" if value > .55 * largest else "#142539")
    fig.savefig(path, dpi=160)
from __future__ import annotations
import base64, io, json, os
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, binary_dilation
from flask import Flask, render_template, request, jsonify, send_from_directory

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / "results"
DATA = PROJECT / "data"
PROCESSED = Path(r"D:\datasets\ISLES-2022\processed_128")
DELIVERABLES = PROJECT / "deliverables"
app = Flask(__name__, template_folder=str(PROJECT / "app" / "templates"), static_folder=str(PROJECT / "app" / "static"))


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def get_metrics():
    out = {}
    for m in ["mlp", "cnn", "unet"]:
        d = load_json(RESULTS / f"metrics_{m}.json")
        if d:
            out[m] = d
    return out


def get_histories():
    out = {}
    for m in ["mlp", "cnn", "unet"]:
        d = load_json(PROJECT / "runs" / m / "history.json", [])
        out[m] = d
    return out


def common_context():
    summary = load_json(DATA / "dataset_summary.json")
    split = load_json(DATA / "splits.json")
    metrics = get_metrics()
    histories = get_histories()
    best_model = max(metrics, key=lambda k: metrics[k]["test"]["dice"]["mean"]) if metrics else "unet"
    best_metrics = metrics.get(best_model)
    return dict(summary=summary, split=split, metrics=metrics, histories=histories,
                best_model=best_model, best_metrics=best_metrics,
                display={"mlp": "MLP", "cnn": "CNN", "unet": "U-Net"})


@app.route("/")
def index():
    return render_template("index.html", **common_context())


@app.route("/dataset")
def dataset():
    ctx = common_context()
    return render_template("dataset.html", **ctx)


@app.route("/models")
def models_page():
    ctx = common_context()
    return render_template("models.html", **ctx)


@app.route("/training")
def training():
    ctx = common_context()
    return render_template("training.html", **ctx)


@app.route("/results")
def results():
    ctx = common_context()
    comparisons = load_json(RESULTS / "comparisons.json", [])
    summary = ctx["summary"]
    meta = {c["case_id"]: c for c in summary["cases"]}
    worst = []
    if "unet" in ctx["metrics"]:
        for r in sorted(ctx["metrics"]["unet"]["per_case"], key=lambda x: x["dice"])[:5]:
            worst.append({**r, "volume": meta[r["case_id"]]["lesion_volume_ml"]})
    return render_template("results.html", comparisons=comparisons, worst_cases=worst, **ctx)


@app.route("/gallery")
def gallery():
    ctx = common_context()
    items = load_json(RESULTS / "gallery.json", [])
    return render_template("gallery.html", gallery=items, **ctx)


@app.route("/demo")
def demo():
    ctx = common_context()
    return render_template("demo.html", embed=bool(request.args.get("embed")), **ctx)


@app.route("/download")
def download():
    files = []
    if DELIVERABLES.exists():
        for p in sorted(DELIVERABLES.iterdir()):
            if p.is_file():
                files.append({"name": p.name, "size": p.stat().st_size})
    return render_template("download.html", files=files)


@app.route("/figures/<path:filename>")
def figures(filename):
    return send_from_directory(RESULTS / "figures", filename)


@app.route("/gallery-img/<path:filename>")
def gallery_img(filename):
    return send_from_directory(RESULTS / "gallery", filename)


@app.route("/downloads/<path:filename>")
def downloads(filename):
    return send_from_directory(DELIVERABLES, filename, as_attachment=True)


@app.route("/api/cases")
def api_cases():
    split = load_json(DATA / "splits.json")
    summary = load_json(DATA / "dataset_summary.json")
    meta = {c["case_id"]: c for c in summary["cases"]}
    cases = []
    for cid in split["test"]:
        v = meta[cid]["lesion_volume_ml"]
        cases.append({"case_id": cid, "label": "病例 " + cid.replace("sub-strokecase", "#"), "volume": v})
    cases.sort(key=lambda x: x["volume"])
    default = cases[len(cases)//2]["case_id"] if cases else ""
    return jsonify({"ok": True, "cases": cases, "default": default})


def overlay_bytes(cid, model, threshold):
    d = np.load(PROCESSED / f"{cid}.npz")
    images, mask = d["images"], d["mask"]
    pz = np.load(RESULTS / f"test_probs_{model}.npz")
    prob = pz[cid]
    areas = mask.reshape(mask.shape[0], -1).sum(axis=1)
    if areas.max() > 0:
        k = int(np.argmax(areas))
    else:
        k = int(np.argmax(prob.reshape(prob.shape[0], -1).sum(axis=1)))
    base = Image.fromarray(images[k, 0]).resize((384, 384), Image.BICUBIC).convert("RGB")
    arr = np.asarray(base).astype(np.float32) / 255.0
    pred = prob[k].astype(np.float32) / 255.0 >= threshold
    pred_big = np.asarray(Image.fromarray((pred * 255).astype(np.uint8)).resize((384, 384), Image.NEAREST)) > 127
    color = np.array([228, 87, 86], dtype=np.float32) / 255.0
    arr[pred_big] = arr[pred_big] * 0.50 + color * 0.50
    gt = mask[k] > 0
    if gt.any():
        edge = gt ^ binary_erosion(gt)
        # no dilation: keep the expert contour as a thin 1-pixel boundary
        edge_big = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).resize((384, 384), Image.NEAREST)) > 127
        arr[edge_big] = np.array([42, 157, 143], dtype=np.float32) / 255.0
    out = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    buf = io.BytesIO(); out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def make_overlay(cid, model, threshold):
    return "data:image/png;base64," + base64.b64encode(overlay_bytes(cid, model, threshold)).decode("ascii")


@app.route("/overlay/<model>/<cid>.png")
def overlay_png(model, cid):
    m = load_json(RESULTS / f"metrics_{model}.json")
    if not m:
        return ("not found", 404)
    return app.response_class(overlay_bytes(cid, model, m["threshold"]), mimetype="image/png")


@app.route("/api/overview")
def api_overview():
    summary = load_json(DATA / "dataset_summary.json")
    split = load_json(DATA / "splits.json")
    metrics = get_metrics()
    best_model = max(metrics, key=lambda k: metrics[k]["test"]["dice"]["mean"]) if metrics else None
    models = {}
    for k, v in metrics.items():
        models[k] = {"params": v["params"], "threshold": v["threshold"], "test": v["test"],
                     "test_micro": v["test_micro"], "dice_ci95": v["test_dice_ci95"]}
    return jsonify({"ok": True, "stats": summary["stats"], "split": split["counts"],
                    "best_model": best_model, "models": models})


@app.route("/api/gallery")
def api_gallery():
    return jsonify({"ok": True, "items": load_json(RESULTS / "gallery.json", [])})


@app.route("/api/training")
def api_training():
    return jsonify({"ok": True, "histories": get_histories(), "metrics": get_metrics()})


@app.route("/api/predict")
def api_predict():
    cid = request.args.get("case", "")
    model = request.args.get("model", "unet")
    if model not in ["mlp", "cnn", "unet"]:
        return jsonify({"ok": False, "error": "unknown model"})
    m = load_json(RESULTS / f"metrics_{model}.json")
    if not m:
        return jsonify({"ok": False, "error": "metrics not found"})
    row = next((r for r in m["per_case"] if r["case_id"] == cid), None)
    if not row:
        return jsonify({"ok": False, "error": "case not in test set"})
    summary = load_json(DATA / "dataset_summary.json")
    meta = {c["case_id"]: c for c in summary["cases"]}
    try:
        img = make_overlay(cid, model, m["threshold"])
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})
    return jsonify({"ok": True, "image": img, "threshold": m["threshold"],
                    "volume": meta[cid]["lesion_volume_ml"],
                    "metrics": {k: row[k] for k in ["dice", "iou", "precision", "recall", "pixel_acc"]}})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)

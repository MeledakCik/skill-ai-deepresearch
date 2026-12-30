"""Offline comparison of three routing inputs for two pinned sentence encoders."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from scripts import sync
from evals.precision.run import cases

MODELS = {
    "mini": ("Xenova/all-MiniLM-L6-v2", "751bff37182d3f1213fa05d7196b954e230abad9",
             "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0",
             "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1"),
    "multi": ("Xenova/paraphrase-multilingual-MiniLM-L12-v2", "2c4055b12046f11709e9df2c122e59ffbdc2f900",
              "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441",
              "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc")
}


def encoder(lab, key):
    files = [lab / (key + suffix) for suffix in ("-tokenizer.json", "-model_quantized.onnx")]
    for file, expected in zip(files, MODELS[key][2:]):
        with file.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError("Unverified asset " + str(file))
    token = Tokenizer.from_file(str(files[0]))
    token.no_padding()
    token.no_truncation()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    model = ort.InferenceSession(str(files[1]), options, providers=["CPUExecutionProvider"])
    names = {inp.name for inp in model.get_inputs()}

    def encode(text):
        ids = np.asarray([token.encode(text).ids], dtype=np.int64)
        feed = dict(input_ids=ids, attention_mask=np.ones_like(ids), token_type_ids=np.zeros_like(ids))
        output = model.run(None, {k: feed[k] for k in names})[0][0]
        vector = output.mean(axis=0)
        return vector / np.linalg.norm(vector), ids.size
    return encode


def evaluate(lab, key):
    encode = encoder(lab, key)
    tasks = cases()
    keys = sorted(sync.SKILLS)
    def descriptions(mode, lang):
        for name in keys:
            label = name.replace("-", " ")
            if mode == "name":
                yield label
            elif mode == "full":
                yield label + ". " + sync.SKILLS[name]["description"]
            else:
                yield label + ". " + sync.FOCUS[name][lang]
    queries = np.stack([encode(row["prompt"])[0] for row in tasks])
    predictions = {r["id"]: {} for r in tasks}
    counts = {}
    for mode in ("name", "full", "adaptive"):
        counts[mode] = {}
        for lang in ("id", "en"):
            inputs = list(descriptions(mode, lang))
            vectors, sizes = zip(*(encode(text) for text in inputs))
            counts[mode][lang] = dict(index_tokens=sum(sizes),
                sha256=hashlib.sha256("\n".join(inputs).encode()).hexdigest())
            ranks = np.argsort(-(queries @ np.stack(vectors).T), axis=1, kind="stable")
            for row, order in zip(tasks, ranks):
                if row["language"] == lang:
                    predictions[row["id"]][mode] = [keys[i] for i in order[:3]]
    return dict(model=MODELS[key][0], revision=MODELS[key][1], runtime=ort.__version__,
                index=counts, results=predictions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("--model", choices=MODELS)
    args = parser.parse_args()
    for key in ([args.model] if args.model else MODELS):
        data = evaluate(args.lab, key)
        (HERE / (key + ".json")).write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf8")
        print(key, {m: sum(data["results"][r["id"]][m][0] == r["route"] for r in cases())
                    for m in ("name", "full", "adaptive")})

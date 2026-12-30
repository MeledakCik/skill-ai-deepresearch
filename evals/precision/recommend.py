"""Offer local candidates. No auto-activation, network, or tool execution."""
import argparse
import json
from pathlib import Path

import numpy as np
from models import MODELS, encoder, sync


def recommend(lab, query, language):
    if not query.strip() or len(query) > 1200:
        raise ValueError("Use one bounded, nonempty objective")
    names = sorted(sync.SKILLS)
    choices = {}
    for key in MODELS:
        encode = encoder(lab, key)
        docs = [name.replace("-", " ") + ". " + sync.FOCUS[name][language] for name in names]
        vectors = np.stack([encode(text)[0] for text in docs])
        vector, _ = encode(query)
        choices[key] = [names[i] for i in np.argsort(-(vectors @ vector), kind="stable")[:3]]
    first = {row[0] for row in choices.values()}
    options = list(dict.fromkeys(name for row in choices.values() for name in row))
    return {"next": "check_scope" if len(first) == 1 else "compare_intent",
            "choices": choices, "scope": {name: sync.SKILLS[name]["description"] for name in options}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("query")
    parser.add_argument("--lang", choices=("id", "en"), required=True)
    args = parser.parse_args()
    print(json.dumps(recommend(args.lab, args.query, args.lang), indent=2, ensure_ascii=False))

"""ReDial seeker annotations and immutable Experiment v1 inputs."""
import csv
import hashlib
import json
from collections import Counter

MAPPING = "62bf7b9d9d643c3a70a6ca6a272c07c99cf1cdeb557e33f7334a44a31a0ca55e"
METADATA = "7886910dd1c4430ab6fef298bdeb933504e571e62b81f46dd08a4fff8f583dca"
FROZEN = {
    "final_matches.csv": MAPPING,
    "split.csv": "2a6de1fb6394842a21dd2ed83a1ac82e9fb674d323ed607f594dd36dcb90beb4",
    "catalogue.csv": "74b63fa8cfcb386fb019f0b91607da690ae4fac59ad56a1312673de8bbeda338",
    "train_data.jsonl": "53dff9d8e3e175adf542635933ea1657d0108846ffb076cc54910e2497f4a89d",
}


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Frozen SHA-256 mismatch: {path}")


def make_example(dialogue, mapping):
    questions = dialogue.get("initiatorQuestions")
    if not isinstance(questions, dict):
        return None
    seeds, targets, seen = set(), set(), set()
    for movie, answers in questions.items():
        qid = mapping.get(str(movie))
        if not qid or not isinstance(answers, dict):
            continue
        if answers.get("seen") == 1:
            seen.add(qid)
        labels = tuple(answers.get(key) for key in ("suggested", "seen", "liked"))
        if labels == (0, 1, 1):
            seeds.add(qid)
        elif labels == (1, 0, 1):
            targets.add(qid)
    # Different ReDial IDs can resolve to the same film. Never drop unseen
    # targets just because they are outside the fitting catalogue.
    targets -= seen
    if seeds and targets:
        return dict(id=str(dialogue["conversationId"]), seeds=seeds, targets=targets, seen=seen)
    return None


def load_frozen(root):
    data = root / "outputs/v0_3_500/daat"
    reports = root / "reports/experiment_v1"
    for name, digest in FROZEN.items():
        verify(data / name, digest)
    verify(reports / "movie_metadata.csv", METADATA)
    manifest = json.loads((data / "manifest.json").read_text(encoding="utf8"))
    expected = dict(seed=42, mapping_sha256=MAPPING, fit_dialogues=8004,
                    validation_dialogues=2002, fit_examples=1612,
                    validation_examples=421, candidate_movies=394,
                    target_definition="suggested=1, seen=0, liked=1",
                    seed_definition="suggested=0, seen=1, liked=1")
    for key, value in expected.items():
        if manifest.get(key) != value:
            raise ValueError(f"Unexpected frozen manifest field: {key}")
    meta = json.loads((reports / "metadata_manifest.json").read_text(encoding="utf8"))
    if (meta["mapping_sha256"], meta["metadata_sha256"], meta["content_weight"],
            meta["rrf_k"]) != (MAPPING, METADATA, 0.25, 60):
        raise ValueError("Genre manifest differs from Notebook 04")

    mapping = {r["redial_movie_id"]: r["wikidata_qid"] for r in rows(data / "final_matches.csv")
               if r["match_status"] in {"auto_matched", "manual_verified"} and r["wikidata_qid"]}
    split = {r["conversation_id"]: r["split"] for r in rows(data / "split.csv")}
    if Counter(split.values()) != {"fit": 8004, "validation": 2002}:
        raise ValueError("Unexpected split counts")
    examples = {"fit": [], "validation": []}
    # Consume each ID once in training file order for paired resampling.
    with (data / "train_data.jsonl").open(encoding="utf8") as stream:
        for line in stream:
            if not line.strip():
                continue
            dialogue = json.loads(line)
            group = split.pop(str(dialogue["conversationId"]), None)
            if group is None:
                raise ValueError("Duplicate or unknown conversation")
            example = make_example(dialogue, mapping)
            if example:
                examples[group].append(example)
    fit, validation = examples["fit"], examples["validation"]
    if split or (len(fit), len(validation)) != (1612, 421):
        raise ValueError("Incomplete split or changed example eligibility")
    catalogue = [r["wikidata_qid"] for r in rows(data / "catalogue.csv")]
    if len(catalogue) != 394 or catalogue != sorted({q for e in fit for q in e["targets"]}):
        raise ValueError("Catalogue differs from fitting targets")
    genres = {r["wikidata_qid"]: set(filter(None, r["genre_qids"].split("|")))
              for r in rows(reports / "movie_metadata.csv")}
    if set(genres) != set(mapping.values()):
        raise ValueError("Metadata does not cover mapped films")
    return fit, validation, catalogue, genres

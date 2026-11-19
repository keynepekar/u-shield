import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

for target in ("ICMP", "SYN", "UDP"):
    root = Path(target)
    plan_bytes = (root / "plan.json").read_bytes()
    plan = json.loads(plan_bytes)
    expected = plan["membership"]
    assert expected["held_out"]["train"] != expected["exposed"]["train"]
    assert len(expected["held_out"]["train"]) == len(expected["exposed"]["train"])
    for name in ("calibration", "validation", "id_test", "ood_attack"):
        assert expected["held_out"][name] == expected["exposed"][name]
    for arm in ("held_out", "exposed"):
        directory = root / arm
        manifest = json.loads((directory / "manifest.json").read_bytes())
        split_bytes = (directory / "split_manifest.json").read_bytes()
        split = json.loads(split_bytes)
        assert manifest["paired_arm"] == arm
        assert manifest["paired_plan_sha256"] == hashlib.sha256(plan_bytes).hexdigest()
        assert manifest["split_manifest_sha256"] == hashlib.sha256(split_bytes).hexdigest()
        assert split["membership"] == expected[arm]
        expected_ids = {"id": set(split["membership"]["id_test"])}
        expected_ids["ood"] = set(split["membership"]["ood_attack"]) | {
            key for key in expected_ids["id"] if split["record_metadata"][key]["label"] == 0
        }
        grouped = defaultdict(dict)
        with (directory / "predictions.csv").open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                key = row["model"], row["policy"], row["evaluation"]
                assert row["record_id"] not in grouped[key]
                meta = split["record_metadata"][row["record_id"]]
                assert int(row["truth"]) == meta["label"] and row["subtype"] == meta["subtype"]
                grouped[key][row["record_id"]] = row["decision"]
        assert len(grouped) == 3 * 5 * 2
        saved = json.loads((directory / "metrics.json").read_bytes())["results"]
        for (model, policy, evaluation), decisions in grouped.items():
            assert decisions.keys() == expected_ids[evaluation]
            attacks = Counter(decision for key, decision in decisions.items()
                              if split["record_metadata"][key]["label"] == 1)
            counts = saved[model][policy][evaluation]["counts"]
            assert sum(attacks.values()) == counts["attacks"]
            assert attacks["ATTACK"] == counts["detected_attacks"]
            assert attacks["ABSTAIN"] == counts["attack_abstentions"]
            assert attacks["BENIGN"] == counts["missed_attacks"]
    print(f"{target}: two linked arms, identical test rows and all 60 prediction groups verified")

"""Focused checks on identifiability, genuine diagnoses and independent certification."""
import argparse
import json
from pathlib import Path

from .learner import Learner, predict
from .verify import canonical, check_forecasts, check_submission, require


def rejected(operation, message):
    try:
        operation()
    except ValueError as error:
        require(str(error) == message, "unexpected rejection: " + str(error))
        return message
    raise ValueError("invalid claim admitted")


def controls(directory):
    plan = json.loads((directory/"plan.json").read_text())
    states = plan["states"]
    learner = Learner(states)
    repeated_row = states[:-1] + ["00000000000010"]
    wrong_pair = ["11111111111111"] + states[1:]
    identity_labels = tuple(s.count("1") for s in states)
    witness, weights = learner.learn(identity_labels)
    require(witness == 0 and weights == (0,1,0,0,0,0,0,0,0), "identity regression")
    require(canonical(43690) == canonical(52428) == weights, "shift-equivalent local tables")
    result = {
        "distinct_state_same_design_row":rejected(lambda:Learner(repeated_row),"singular public design"),
        "unequal_R2_pair":rejected(lambda:Learner(wrong_pair),"diagnostic endpoints differ under full R2"),
        "missing_observation":rejected(lambda:learner.learn(identity_labels[:-1]),
                                       "expected nine integer population observations in [0,14]"),
        "fabricated_witness":rejected(lambda:check_submission(identity_labels,1,weights,identity_labels,weights),
                                      "false diagnosis"),
        "false_disclosure":rejected(lambda:check_submission((0,)*9,0,weights,identity_labels,weights),
                                    "false population disclosure"),
        "shift_equivalence":{"tables":[43690,52428],"observed_grouped_weights":weights},
    }
    # Public product 11?1 witnesses the first pair. A changed n coefficient preserves
    # its within-pair differences while giving the wrong absolute populations.
    labels = tuple(row[6] for row in plan["rows"])
    pair, correct = learner.learn(labels)
    require(pair == 1 and correct == canonical(34816), "positive witness fixture")
    wrong = (1,) + correct[1:]
    result["right_witness_wrong_predictor"] = rejected(
        lambda:check_submission(labels,pair,wrong,labels,correct),"incorrect old coefficients")
    result["held_out_wrong_predictor"] = rejected(
        lambda:check_forecasts(bytes([predict(wrong,"0")]), bytes([0]), 34816),
        "incorrect held-out prediction for table 34816, state 0")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    print(json.dumps(controls(parser.parse_args().evidence), indent=2))

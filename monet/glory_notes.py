"""An actor's working notes. Only the evidence ledger owns observations."""

from copy import deepcopy


def revise(notes, patch, visible_ids):
    """Keep stable source references while earlier unread mail can still arrive."""
    updated = deepcopy(notes)
    for field, value in patch.items():
        if value is None:
            updated.pop(field, None)
        elif field == "判断":
            beliefs = updated.setdefault(field, {})
            for subject, entry in value.items():
                if entry is None:
                    beliefs.pop(subject, None)
                else:
                    beliefs[subject] = {
                        "猜测": entry["猜测"],
                        "依据": [visible_ids[i - 1] for i in entry["依据"]],
                    }
            if not beliefs:
                updated.pop(field)
        else:
            updated[field] = value
    return updated


def personal_copy(notes, visible_ids):
    result = deepcopy(notes)
    if "判断" in result:
        numbers = {ref: i for i, ref in enumerate(visible_ids, 1)}
        for entry in result["判断"].values():
            entry["依据"] = [numbers[ref] for ref in entry["依据"]]
    return result

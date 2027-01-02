"""Stem plan validation shared by the UI job queue and tests."""

CUSTOM_STEMS = ("vocals", "guitar", "bass", "drums", "piano", "other")
# A plan may also name the guitar-split outputs, both as own files and as group
# members; they are produced mid-run by the split, not by the separation model.
PLAN_STEMS = (*CUSTOM_STEMS, "lead", "rhythm")


def selection_stems(preset, stems=None):
    if preset == "vocals":
        return ["vocals", "instrumental"]
    if preset != "custom":
        raise ValueError("Choose vocals/instrumental or custom separation.")
    if not isinstance(stems, list) or not stems:
        raise ValueError("Select at least one instrument.")
    unknown = [stem for stem in stems
               if not isinstance(stem, str) or stem not in CUSTOM_STEMS]
    if unknown:
        raise ValueError(f"Unknown custom stem: {', '.join(map(str, unknown))}.")
    return list(dict.fromkeys(stems))


def validate_group(group, allowed=PLAN_STEMS):
    """None keeps the legacy `--stems other,…` folding; a list is an explicit plan."""
    if group is None:
        return None
    if not isinstance(group, list):
        raise ValueError("Invalid stem plan.")
    unknown = [name for name in group
               if not isinstance(name, str) or name not in allowed]
    if unknown:
        raise ValueError(f"Unknown stem in the plan: {', '.join(map(str, unknown))}.")
    return list(dict.fromkeys(group))


def deformer_plan(model, preset, stems, group):
    from ..audio.pipeline import DEFORMER_MODELS, DEFORMER_STEMS

    if not isinstance(model, str) or model not in DEFORMER_MODELS or preset != 'custom':
        raise ValueError('Choose a supported model for custom separation.')
    if stems is None:
        raise ValueError('Choose at least one instrument.')
    chosen = validate_group(stems, DEFORMER_STEMS)
    grouped = validate_group(group, DEFORMER_STEMS)
    if not (chosen or grouped):
        raise ValueError('Select at least one instrument.')
    if set(chosen).intersection(grouped or []):
        raise ValueError('A stem cannot be both separate and grouped.')
    return chosen, grouped


def plan_stems(preset, stems, group=None):
    """Own files for a job. An explicit plan may keep none of them, as long as
    something is folded; the empty list is then deliberate, not a mistake."""
    if group is None:
        return selection_stems(preset, stems)
    if not isinstance(stems, list):
        raise ValueError("Invalid stem plan.")
    # `lead`/`rhythm` are legal own files: they arrive from the guitar split.
    unknown = [stem for stem in stems
               if not isinstance(stem, str) or stem not in PLAN_STEMS]
    if unknown:
        raise ValueError(f"Unknown stem in the plan: {', '.join(map(str, unknown))}.")
    chosen = list(dict.fromkeys(stems))
    if not chosen and not group:
        raise ValueError("Select at least one instrument.")
    return chosen

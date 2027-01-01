"""Validate public delegation fields and format one coordinator report."""

import json
import re


MAX_BYTES = 128 * 1024
_SLUG = r"[a-z][a-z0-9-]{0,31}"
_LIMITS = {"step": 32, "scope": 120, "purpose": 100}
_DECISIONS = ("outside", "plan_attack", "second_opinion")
_STATES_RU = {
    "declined": "отклонено",
    "unanswered": "без ответа",
    "inapplicable": "неприменимо",
    "completed": "выполнено",
    "off": "отключено",
}
_FIELDS = {"id", "role", "model", "effort", "prompt_sha256", "approval",
           *_LIMITS, *_DECISIONS}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest key")
        result[key] = value
    return result


def _validate(item):
    if not isinstance(item, dict):
        raise ValueError("Invalid notice fields")
    marked = item.get("binding") == "marked"
    if item.keys() != (_FIELDS | {"binding"} if marked else _FIELDS):
        raise ValueError("Invalid notice fields")
    if item["effort"] is not None or any(
        not isinstance(item[key], str) for key in _FIELDS if key != "effort"
    ):
        raise ValueError("Invalid notice field type")
    pattern = r"(?!ah-plan-)[a-zA-Z][a-zA-Z0-9_-]{0,63}" if marked else "ah-plan-" + _SLUG
    if (not re.fullmatch(_SLUG, item["id"]) or item["role"] == "ah-plan-critic"
            or not re.fullmatch(pattern, item["role"])):
        raise ValueError("Invalid assignment ID or role")
    if not re.fullmatch(r"[a-f0-9]{64}", item["prompt_sha256"]):
        raise ValueError("Invalid prompt digest")
    if item["model"] not in {"sonnet", "opus", "haiku"} or item["approval"] != "owner-approved":
        raise ValueError("Invalid model or approval")
    if any(item[key] not in _STATES_RU for key in _DECISIONS):
        raise ValueError("Invalid coordinator decision")
    for key, limit in _LIMITS.items():
        value = item[key]
        # isprintable excludes terminal controls, bidi controls and line separators.
        if (not 1 <= len(value) <= limit or value != value.strip()
                or "|" in value or not value.isprintable()):
            raise ValueError("Invalid public notice text")


def parse_list(data: bytes) -> list:
    """Decode a bounded list without duplicate object keys."""
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise ValueError("Invalid manifest input")
    try:
        items = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError):
        raise ValueError("Invalid manifest JSON") from None
    if not isinstance(items, list) or not 1 <= len(items) <= 128:
        raise ValueError("Invalid assignment list")
    return items


def parse_manifest(data: bytes) -> dict:
    """Return all assignments by ID or reject the entire UTF-8 manifest."""
    assignments = {}
    for item in parse_list(data):
        _validate(item)
        if item["id"] in assignments:
            raise ValueError("Duplicate assignment ID")
        assignments[item["id"]] = item
    return assignments


def render(assignment: dict, language: str) -> str:
    """Format public fields only. Reported decisions do not confer authority."""
    _validate(assignment)
    if language == "en":
        line = ("id={id} | step={step} | scope={scope} | purpose={purpose} | count=1 | "
                "role={role} | requested model={model} | effort not requested | "
                "coordinator-reported approval={approval}")
    elif language == "ru":
        assignment = dict(assignment, **{key: _STATES_RU[assignment[key]] for key in _DECISIONS})
        line = ("id={id} | шаг={step} | объём={scope} | цель={purpose} | количество=1 | "
                "роль={role} | запрошенная модель={model} | effort не запрошен | "
                "по данным координатора, одобрение владельца получено")
    else:
        raise ValueError("Unsupported notice language")
    return (line + ", outside={outside}, plan_attack={plan_attack}, "
            "second_opinion={second_opinion}").format_map(assignment)

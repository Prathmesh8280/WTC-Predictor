"""Strict YAML loading.

`yaml.safe_load` silently keeps the last of any duplicate mapping keys, so a scenario
file that lists the same Test twice is read as the second value with no warning
(validation report, AUD-01). Every YAML file in this project is therefore read with a
loader that rejects duplicate keys instead.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class DuplicateKeyError(ValueError):
    """A YAML mapping contained the same key twice."""


class StrictLoader(yaml.SafeLoader):
    """SafeLoader that refuses duplicate mapping keys."""


def _construct_mapping(loader: StrictLoader, node: yaml.MappingNode, deep: bool = False):
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            mark = key_node.start_mark
            raise DuplicateKeyError(
                f"duplicate key {key!r} at line {mark.line + 1}, column {mark.column + 1}"
                f" of {mark.name}"
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


StrictLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping
)


def load_yaml(path: str | Path) -> Any:
    """Parse a YAML file, rejecting duplicate mapping keys."""
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as f:
            return yaml.load(f, Loader=StrictLoader)
    except DuplicateKeyError as e:
        raise DuplicateKeyError(f"{path}: {e}") from None


def load_yaml_text(text: str, name: str = "<string>") -> Any:
    """Parse YAML from a string, rejecting duplicate mapping keys."""
    try:
        return yaml.load(text, Loader=StrictLoader)
    except DuplicateKeyError as e:
        raise DuplicateKeyError(f"{name}: {e}") from None

# Hand-written compatibility shim recreating `CreateKeyV1Request`, which Fern removed in the
# 2026-12-01 regen when `manage.v1.projects.keys.create` moved from a single opaque `request`
# argument to explicit keyword arguments.
#
# The type stays on the public import surface for two reasons: callers import it directly, and
# the permanently frozen `create_key_v1request_one.py` alias (which preserves an even older
# public name) imports it. Without this module that alias raises ModuleNotFoundError.
#
# The definition is byte-for-byte what the generator used to emit, so the identity assertions in
# tests/custom/test_compat_aliases.py continue to hold.

import typing

CreateKeyV1Request = typing.Union[typing.Any]

# Hand-written compatibility shim recreating `CreateKeyV1RequestParams`, which Fern removed in
# the 2026-12-01 regen when `manage.v1.projects.keys.create` moved from a single opaque `request`
# argument to explicit keyword arguments. See the matching note in
# `src/deepgram/types/create_key_v1request.py`.

import typing

CreateKeyV1RequestParams = typing.Union[typing.Any]

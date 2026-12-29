# Feature routes

One file for each feature's routes, so that two tasks do not edit the same one.

## Public functions

`add_feature_routes(app, database)` in [__init__.py](__init__.py) adds them all.

## Rules that must stay true

1. A file here has `add_routes(app, database)`. It is found by itself.
2. No business rules here, as in the rest of the [API](../README.md).

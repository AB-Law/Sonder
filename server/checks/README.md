# Checks

Small scripts for the limits that no ready-made tool covers. `make check` runs
them, and so does GitHub on every pull request.

- [file_length.py](file_length.py): no source file over 300 lines. Tests and
  migrations are exempt.
- [docs.py](docs.py): every package in `server/sonder` has a README, READMEs
  stay within their length limits, and links to files work.

Tests are in [tests/checks](../tests/checks/test_docs.py).

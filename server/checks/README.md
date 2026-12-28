# Checks

Small scripts for the limits that no ready-made tool covers. `make check` runs
them, and so does GitHub on every pull request.

- [file_length.py](file_length.py): no source file over 300 lines. Tests and
  migrations are exempt.
- [docs.py](docs.py): every package in `server/sonder` has a README, READMEs
  stay within their length limits, and links to files work.
- [migrations.py](migrations.py): new migrations are named after their issue,
  and two that have no set order change different tables.

Tests are in [tests/checks](../tests/checks), for
[documents](../tests/checks/test_docs.py),
[file lengths](../tests/checks/test_file_length.py) and
[migrations](../tests/checks/test_migrations.py).

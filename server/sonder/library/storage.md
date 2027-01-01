# The storage limit

On a hosted server each account can keep `SONDER_STORAGE_LIMIT_MB`, 2048 MB
unless set. Your own copy has no limit.

## What is counted

Every saved version of every note, pictures, imported PDFs, a zip that waits to
be imported, and every other row the account owns: tags, spaces, links, types,
what AI found. The paragraphs kept for search are made from the notes and are not.

## What is refused when there is no room

Everything that keeps something new: a note or a version, a thought, a tag, a
space, a link, a picture, an import. The reply is 507 and nothing is stored.
Reading, searching, export, privacy settings and deleting always work, so there
is a way to make room. A new route is covered unless
[limits.py](../api/limits.py) lists it.

## How often an account may call

On a hosted server: 600 calls a minute, and of those 6 exports and 20 imports in
ten minutes ([rate_limit.py](../api/rate_limit.py)). The reply is 429.

A folder import is checked before it starts: what its Markdown files add up to
unpacked must fit.

A request body can be up to 20 MB, and a zip 500 MB
([request limits](../api/limits.py)).

## Where it lives

[storage_service.py](storage_service.py) counts, and
[notes/size_service.py](../notes/size_service.py) adds up the writing.
[test_storage_limit.py](../../tests/api/test_storage_limit.py) covers HOST-10.

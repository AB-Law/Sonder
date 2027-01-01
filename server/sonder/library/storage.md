# The storage limit

On a hosted server each account can keep `SONDER_STORAGE_LIMIT_MB`, 2048 MB
unless set. Your own copy has no limit.

## What is counted

Every saved version of every note, pictures, imported PDFs, and a zip that waits to be
imported. Tags, links, settings and what AI found are small and are not.

## What is refused when there is no room

A new note or version, a restored one, a thought for the Inbox, a picture and a
folder import. The reply is 507 and nothing is stored. Reading, export and
deleting always work, so there is a way to make room.

A folder import is checked before it starts: what its Markdown files add up to
unpacked must fit.

A request body can be up to 20 MB, and a zip 500 MB
([request limits](../api/limits.py)).

## Where it lives

[storage_service.py](storage_service.py) counts, and
[notes/size_service.py](../notes/size_service.py) adds up the writing.
[test_storage_limit.py](../../tests/api/test_storage_limit.py) covers HOST-10.

# 0001: the backend stack

## Problem

The backend saves writing quickly and does slow AI work on it afterwards.

## Chosen

- Python with FastAPI.
- One codebase with firm module walls, run as an API and a worker.
- PostgreSQL with pgvector, for notes, links and search by meaning.
- Procrastinate, a job queue that lives in PostgreSQL.

## Rejected

- C# and Rust: most waiting is on AI and the database, which neither speeds up.
- A separate graph database: a second store to run and keep in step.
- Microservices: more network failures and harder testing, with no gain.
- A separate queue server: a note and its job could not be saved together.

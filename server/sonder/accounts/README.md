# Accounts

Sign-in, preferences and consent. Preferences and consent are not built yet.

## Public functions

`Accounts` in [service.py](service.py):

- `register(new)` creates the one account and signs in.
- `sign_in(credentials)` signs a browser in and returns its token.
- `sign_out(token)` ends that sign-in.
- `signed_in(token)` gives the account, or nothing.
- `is_registered()` says whether the account exists.

The data and errors are in [schemas.py](schemas.py). `Account.id`, an
`AccountId`, names the owner of stored writing and is not sent to the browser.

## Rules that must stay true

1. One account per copy. The database refuses a second one.
2. A password is never stored, logged or sent back. Only its Argon2 hash is kept.
3. A refused sign-in never says whether the email or the password was wrong.
4. Consent to send private text to a cloud model is off until you turn it on.

## Decisions

- Passwords have 15 to 1024 characters, with no rules about symbols. Length
  matters most. See [passwords.py](passwords.py).
- The browser holds a random token and the database holds only its hash, so
  signing out really ends it. It lasts 30 days. See [tokens.py](tokens.py).
- The email is only a name to sign in with. Sonder never sends email, so a
  forgotten password cannot be reset from the app yet.

## Tests

[tests/accounts](../../tests/accounts/test_sign_in.py). Test case IDs start
with `ACCT`.

## Where to look next

- [How the backend fits together](../../README.md)
- [The cookie and the routes](../api/README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)

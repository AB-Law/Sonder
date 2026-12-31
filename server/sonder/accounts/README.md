# Accounts

Sign-in, preferences and consent. Consent is not built yet.

## Public functions

`Accounts` in [service.py](service.py):

- `register(new)` creates an account and signs in. Only one, unless the server
  is [hosted](../../../docs/decisions/0004-hosted-mode.md).
- `sign_in(credentials)` signs a browser in and returns its token.
- `sign_out(token)` ends that sign-in.
- `reset_password(owner, new)` sets a new password without the old one and ends
  that account's sign-ins. Only [cli](../cli/README.md) calls it.
- `signed_in(token)` gives the account, or nothing.
- `is_registered()` says whether there is any account.
- `owner_ids()` names every account, for the [worker](../worker/README.md).
- `for_command(email)` gives the account a [cli](../cli/README.md) command acts
  on.
- `preferences(owner)` and `set_preferences(owner, chosen)` read and replace the
  theme and time zone.

The data and errors are in [schemas.py](schemas.py). `Account.id`, an
`AccountId`, names the owner of stored writing and is not sent to the browser.

## Rules that must stay true

1. A copy that is not hosted has one account at most, even if two register at
   once. No two accounts share an email.
2. A password is never stored, logged or sent back. Only its Argon2 hash is kept.
3. A refused sign-in never says whether the email or the password was wrong.
4. Consent to send private text to a cloud model is off until you turn it on.

## Decisions

- Passwords have 15 to 1024 characters, with no rules about symbols. Length
  matters most. See [passwords.py](passwords.py).
- The browser holds a random token and the database holds only its hash, so
  signing out really ends it. It lasts 30 days. See [tokens.py](tokens.py).
- The email is only a name to sign in with. Sonder never sends email.
- A forgotten password is reset by a command on the computer that runs Sonder,
  never by the web app or its API: whoever can run it already controls the copy.
- Preferences are columns of the account, so they belong to it and no other.
- A time zone is an IANA name, such as `Asia/Kolkata`, checked against
  [time_zones.py](time_zones.py). It is empty until the app first opens, and
  then takes the computer's. It does not change by itself after that.

## Tests

[tests/accounts](../../tests/accounts/test_sign_in.py) and
[test_preferences.py](../../tests/api/test_preferences.py), and the reset in
[tests/cli](../../tests/cli/test_reset_password.py). Test case IDs start
with `ACCT`.

## Where to look next

- [How the backend fits together](../../README.md)
- [The cookie and the routes](../api/README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)

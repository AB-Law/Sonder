# Accounts

Sign-in, preferences and consent. Consent is not built yet.

## Public functions

`Accounts` in [service.py](service.py):

- `register(new, address)` creates an account and signs in. Only one, unless the
  server is [hosted](../../../docs/decisions/0004-hosted-mode.md), where each
  needs an invitation and uses it up.
- `sign_in(credentials, address)` signs a browser in and returns its token.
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

`Invitations` in [invitations_service.py](invitations_service.py) has
`make(lasts)`, which gives a new invitation code. Only the
[cli](../cli/README.md) calls it.

[deletion_service.py](deletion_service.py) has `confirm_password`, then
`remove_account`, which removes the account and every row it owns in the
caller's transaction. Only the [library](../library/README.md) calls them.

The data and errors are in [schemas.py](schemas.py). `Account.id`, an
`AccountId`, names the owner of stored writing and is not sent to the browser.

## Rules that must stay true

1. A copy that is not hosted has one account at most, even if two register at
   once. No two accounts share an email.
2. A password is never stored, logged or sent back. Only its Argon2 hash is kept.
3. A refused sign-in never says whether the email or the password was wrong.
4. A hosted server creates no account without an invitation, and an invitation
   works once. Only its hash is kept.
5. Too many wrong passwords or invitations are refused for 15 minutes, however
   many arrive at once. See [attempts.py](attempts.py).
6. Consent to send private text to a cloud model is off until you turn it on.

## Decisions

- Deleting an account needs the password again, with the same limits as signing
  in. Counts of wrong tries are hashes, and are gone after 15 minutes.
- Passwords have 15 to 1024 characters, with no rules about symbols. Length
  matters most. See [passwords.py](passwords.py).
- The browser holds a random token and the database holds only its hash, so
  signing out really ends it. It lasts 30 days. See [tokens.py](tokens.py).
- Wrong passwords are counted for one address and email (5) and for the email
  alone (50). A stranger elsewhere cannot lock you out with a few, and many
  places cannot keep guessing. Wrong invitations are counted for an address (10),
  and wrong passwords for an address whatever the email (30), so it cannot go
  through email after email.
- An invitation lasts 7 days, or what the command is told.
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
with `ACCT`. Deleting an account is in
[test_account_deletion.py](../../tests/library/test_account_deletion.py)
(`HOST-7`). Invitations and the limits are in
[test_invitations.py](../../tests/api/test_invitations.py), `HOST`.

## Where to look next

- [How the backend fits together](../../README.md)
- [The cookie and the routes](../api/README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)

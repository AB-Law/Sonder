# Security check

What was checked before the first invitation
([issue 315](https://github.com/AB-Law/Sonder/issues/315)), and what was not.

## Checked

By reading the code and with tests, on a computer with made-up data.

| What | Held by |
| --- | --- |
| Every route refuses a stranger | `ACCT-12` |
| No route gives a second account the first one's data, or changes it (`HOST-16`) | [test_other_account.py](../server/tests/api/test_other_account.py) |
| Passwords, sign-in cookie, invitations, limits on wrong tries | `ACCT`, `HOST-5`, `HOST-6` |
| A hosted server has no API page, and calls no typed address | [test_hardening.py](../server/tests/api/test_hardening.py), hosted tests |
| Changes from another site's page are refused | the same file |
| Pages carry a content security policy and refuse to be framed | [test_web_headers.py](../server/tests/hosting/test_web_headers.py) |
| One account's room counts every row it owns, and how often it may call is limited | [test_use_limits.py](../server/tests/api/test_use_limits.py) |
| Uploads: images by their first bytes, zips never unpacked and limited in size | library tests |
| Errors that are logged hold nothing that was written | [test_service.py](../server/tests/database/test_service.py) |
| No known vulnerability in the libraries used when running (`npm audit`, `pip-audit`) | run by hand, 1 January 2027 |

The browser tests were run once against the built app behind nginx with these
headers, and the policy blocked nothing.

## Scanned with ZAP

ZAP 2.17.1 was run on 1 January 2027 against a copy with made-up notes, safe
scans first and then attacking ones, over plain http and without Caddy. It
reported no SQL injection or cross-site scripting. It found an old nginx, the
nginx version being told, and an error when a rebuild was cancelled as it
started, all since fixed. The policy still allows inline styles, which the
editor and graph need. The fixed copy has not been scanned again.

## Not checked

- ZAP did not get a file past the upload checks, reach anything that needs an
  AI model, or try sign-out or account deletion.
- Nothing on a real server: HTTPS, the certificate, which ports are open, and
  whether the visitor's address arrives through Caddy.
- The Docker images were not built or scanned here.
- The restore of a backup on a server.
- What happens under heavy traffic.

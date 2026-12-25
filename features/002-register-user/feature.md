---
slug: register-user
title: Register a user
outcome: A new user can register with a unique username and gets a user ID to use in later requests.
status: ready
autonomy_level: low
assignee: local
area: users
created: 2026-12-25
branch: register-user
roadmap_ref: register-user
tracker_ref: local://register-user
source_links:
  - CHARTER.md
---

# Register a user

## Outcome

A new user can register with a unique username and gets a user ID to use in later requests.

## Scope

In scope:

- Register with a username only
- Clear errors for a taken username and for a username that is not allowed
- The first database table and its migration
- Acceptance tests that start the app once and clear the data between tests. Only tests that stop or start parts restart the app

Out of scope:

- Passwords and login (see the charter)
- Quota calculation at registration (part of `calculate-quota`)
- Changing, deleting, listing or searching users

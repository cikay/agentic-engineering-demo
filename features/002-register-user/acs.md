---
ac_count: 5
high_priority_count: 4
discovered: 2026-12-25
---

# Acceptance criteria: register a user

## AC-1: Register with a username

Priority: high
Type: happy path

A new user registers with a username that nobody has. The user gets a user ID and sees the registered username. Each user gets a different ID.

## AC-2: A taken username is refused

Priority: high
Type: error

When a username is already taken, the registration is refused with the error `this username is already taken`. The first user stays unchanged.

## AC-3: A username that is not allowed is refused

Priority: high
Type: error

A username has 3 to 30 characters and starts with a letter. Allowed are the lowercase letters a to z, digits and the underscore. Uppercase letters are not allowed. Any other username, or a missing one, is refused with an error that explains the rule. No user is registered.

## AC-4: Two people register the same username at the same time

Priority: high
Type: edge case

When several people register the same username at the same moment, exactly one of them gets it. All others get the error `this username is already taken`.

## AC-5: Registered users stay after a restart

Priority: medium
Type: data lifecycle

After the app stops and starts again, a registered username is still taken.

---
slug: donate-to-pool
title: Donate fake money to the pool
outcome: A registered user can donate fake money to the shared pool, and everyone can see the pool amount and the donations.
status: ready
autonomy_level: low
assignee: local
area: donations
created: 2026-12-26
branch: donate-to-pool
roadmap_ref: donate-to-pool
tracker_ref: local://donate-to-pool
source_links:
  - CHARTER.md
---

# Donate fake money to the pool

## Outcome

A registered user can donate fake money to the shared pool, and everyone can see the pool amount and the donations.

## Scope

In scope:

- A registered user donates an amount, using their user ID
- The donor gets the donation ID and the donated amount
- One shared pool that starts at 0
- Showing the pool amount
- Listing the donations
- Clear errors for an amount that is not allowed and for an unknown user
- The database tables for donations and the pool, and their migration

Out of scope:

- Real payments (see the charter)
- Quota calculation after a donation (part of `calculate-quota`)
- Taking money from the pool for messages (part of `send-message`)
- Changing or cancelling donations
- Searching or filtering the donations

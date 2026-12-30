---
slug: send-message
title: Send a message within the quota
outcome: A registered user can send messages until the daily quota, and each message takes 0.2 from the pool.
status: ready
autonomy_level: low
assignee: local
area: messages
created: 2026-12-29
branch: send-message
roadmap_ref: send-message
tracker_ref: local://send-message
source_links:
  - CHARTER.md
---

# Send a message within the quota

## Outcome

A registered user can send messages until the daily quota, and each message takes 0.2 from the pool.

## Scope

In scope:

- A registered user sends a message, using their user ID
- Calculating the quota when a user sends a message, with the quota rule in the charter
- Counting the messages that each user sent today
- Taking 0.2 from the pool for each message
- Clear errors for a user without quota, an unknown user, and a message text that is not allowed
- The database table for messages, and its migration

Out of scope:

- Showing the quota or the messages to users
- Saving the quota, or calculating it in a scheduled job
- Real message delivery or AI replies (see the charter)

# Acceptance specs: register a user

Each scenario has a tag that links it to a criterion in `acs.md`.

Feature: Register a user

@AC-1
Scenario: Register with a free username
  Given there are no registered users
  When a new user registers as "ayse"
  Then the registration is accepted
  And the user gets a user ID and the username "ayse"
  And there is 1 registered user

@AC-1
Scenario: Each user gets a different ID
  Given there are no registered users
  When a new user registers as "ayse"
  And a new user registers as "baran"
  Then the 2 users have different user IDs

@AC-1
Scenario Outline: Usernames that are just inside the rule
  Given there are no registered users
  When a new user registers as "<username>"
  Then the registration is accepted
  And the user gets a user ID and the username "<username>"

  Examples:
    | username                       |
    | ali                            |
    | abcdefghij_abcdefghij_12345678 |
    | a_1                            |

@AC-2
Scenario: A taken username is refused
  Given "ayse" is registered
  When a new user registers as "ayse"
  Then the registration is refused with "this username is already taken"
  And there is 1 registered user
  And the user ID of "ayse" is unchanged

@AC-3
Scenario Outline: A username that is not allowed is refused
  Given there are no registered users
  When a new user registers as "<username>"
  Then the registration is refused with "a username has 3 to 30 characters, starts with a letter, and uses only lowercase letters a to z, digits and _"
  And there are no registered users

  Examples:
    | username                        |
    |                                 |
    | al                              |
    | abcdefghij_abcdefghij_123456789 |
    | Ayse                            |
    | ayşe                            |
    | ali veli                        |
    | ali-veli                        |
    | 1ali                            |
    | _ali                            |
    | 123                             |
    | ___                             |

@AC-3
Scenario: A missing username is refused
  Given there are no registered users
  When a new user registers without a username
  Then the registration is refused with "a username has 3 to 30 characters, starts with a letter, and uses only lowercase letters a to z, digits and _"
  And there are no registered users

@AC-4
Scenario: Several people register the same username at the same time
  Given there are no registered users
  When 10 people register as "ayse" at the same time
  Then exactly 1 registration is accepted
  And the other 9 registrations are refused with "this username is already taken"
  And there is 1 registered user

@AC-5
Scenario: Registered users stay after a restart
  Given "ayse" is registered
  When the developer stops the app and starts it again
  And a new user registers as "ayse"
  Then the registration is refused with "this username is already taken"

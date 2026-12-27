# Acceptance specs: donate fake money to the pool

Each scenario has a tag that links it to a criterion in `acs.md`.

Feature: Donate fake money to the pool

@AC-1
Scenario: Donate to the pool
  Given "ayse" is registered
  When "ayse" donates 50
  Then the donation is accepted
  And the donor gets a donation ID and the amount 50.00
  And the pool amount is 50.00

@AC-2
Scenario: One user donates the same amount again
  Given "ayse" is registered
  When "ayse" donates 50
  And "ayse" donates 50
  Then the 2 donations have different donation IDs
  And the list shows 2 donations
  And the pool amount is 100.00

@AC-2
Scenario: The pool is the exact sum of the donations from all users
  Given "ayse" is registered
  And "baran" is registered
  When "ayse" donates 0.10
  And "baran" donates 0.20
  Then the pool amount is 0.30

@AC-3
Scenario Outline: Amounts that are just inside the rule
  Given "ayse" is registered
  When "ayse" donates <amount>
  Then the donation is accepted
  And the donor gets a donation ID and the amount <saved>
  And the pool amount is <saved>

  Examples:
    | amount  | saved      |
    | 0.01    | 0.01       |
    | 5       | 5.00       |
    | 5.5     | 5.50       |
    | 1000000 | 1000000.00 |

@AC-3
Scenario Outline: An amount that is not allowed is refused
  Given "ayse" is registered
  And "ayse" donated 20
  When "ayse" donates <amount>
  Then the donation is refused with "an amount is more than 0 and at most 1,000,000, with at most 2 decimal places"
  And the list shows 1 donation
  And the pool amount is 20.00

  Examples:
    | amount     |
    | 0          |
    | -5         |
    | 0.001      |
    | 5.555      |
    | 1000000.01 |
    | abc        |
    | NaN        |
    | Infinity   |

@AC-3
Scenario: A missing amount is refused
  Given "ayse" is registered
  When "ayse" donates without an amount
  Then the donation is refused with "an amount is more than 0 and at most 1,000,000, with at most 2 decimal places"
  And the list is empty
  And the pool amount is 0.00

@AC-3
Scenario: An amount that is not sent as text is refused
  Given "ayse" is registered
  When "ayse" donates 50 as a number, not as text
  Then the donation is refused with "an amount is more than 0 and at most 1,000,000, with at most 2 decimal places"
  And the list is empty
  And the pool amount is 0.00

@AC-4
Scenario: An unknown user cannot donate
  Given "ayse" is registered
  When someone donates 50 with a user ID that is not registered
  Then the donation is refused with "this user does not exist"
  And the list is empty
  And the pool amount is 0.00

@AC-4
Scenario: A donation without a user ID is refused
  Given "ayse" is registered
  When someone donates 50 without a user ID
  Then the donation is refused with "this user does not exist"
  And the list is empty
  And the pool amount is 0.00

@AC-4
Scenario: A user ID in the wrong format is refused
  Given "ayse" is registered
  When someone donates 50 with the user ID "abc"
  Then the donation is refused with "this user does not exist"
  And the list is empty
  And the pool amount is 0.00

@AC-5
Scenario: Several users donate at the same time
  Given 10 users are registered
  When the 10 users donate 10.10 each at the same time
  Then all 10 donations are accepted
  And the list shows 10 donations
  And the pool amount is 101.00

@AC-6
Scenario: Donations and the pool stay after a restart
  Given "ayse" is registered
  And "ayse" donated 50
  When the developer stops the app and starts it again
  Then the list shows 1 donation
  And the pool amount is 50.00

@AC-7
Scenario: The pool is empty before the first donation
  Given there are no registered users
  When someone opens the pool
  Then the pool amount is 0.00

@AC-8
Scenario: The list is empty before the first donation
  Given there are no registered users
  When someone opens the list of donations
  Then the list is empty

@AC-8
Scenario: The list shows the donations of all users, newest first
  Given "ayse" is registered
  And "baran" is registered
  And "ayse" donated 50
  And "baran" donated 20.5
  When someone opens the list of donations
  Then the list shows 2 donations
  And donation 1 in the list is 20.50 from "baran"
  And donation 2 in the list is 50.00 from "ayse"
  And each donation in the list shows its ID and the time it was created, in UTC
  And the list does not show any user ID

@AC-8
Scenario: The list has at most the 50 newest donations
  Given "ayse" is registered
  And "ayse" made 51 donations, with the amounts 1 to 51
  When someone opens the list of donations
  Then the list shows 50 donations
  And donation 1 in the list is 51.00 from "ayse"
  And donation 50 in the list is 2.00 from "ayse"

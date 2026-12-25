# Acceptance specs: project skeleton

Each scenario has a tag that links it to a criterion in `acs.md`.

Feature: Project skeleton

@AC-1
Scenario: Start every part with one command
  Given the app is not running
  And the developer uses the example settings
  When the developer starts the app with the start command
  Then the API, PostgreSQL, Redis, the background worker and the scheduler are running

@AC-2
Scenario: The health check shows a healthy app
  Given the app is running
  When the developer opens the health check
  Then the health check says the app is healthy
  And the health check shows PostgreSQL as working
  And the health check shows Redis as working
  And the health check shows the background worker as working

@AC-3
Scenario: The worker runs a test job
  Given the app is running
  When the developer sends a test job
  Then the test job is shown as finished within 10 seconds

@AC-4
Scenario: The scheduler starts the test job by itself
  Given the app is running
  When the developer waits 2 minutes without sending a job
  Then at least 1 test job started by the scheduler is shown as finished

@AC-5
Scenario Outline: The health check names the part that is down
  Given the app is running
  When <stopped_part> stops
  And the developer opens the health check
  Then the health check says the app is unhealthy
  And the health check shows <stopped_part> as down
  And the health check shows <other_part> as working

  Examples:
    | stopped_part          | other_part |
    | PostgreSQL            | Redis      |
    | Redis                 | PostgreSQL |
    | the background worker | PostgreSQL |

@AC-6
Scenario: Starting the app does not change the database structure
  Given the database structure is not up to date
  When the developer starts the app with the start command
  Then the database structure is still not up to date

@AC-6
Scenario: Update the database structure with a separate command
  Given the app is running
  And the database structure is not up to date
  When the developer runs the database update command
  Then the database structure is up to date

@AC-6
Scenario: Run the database update command again
  Given the app is running
  And the database structure is up to date
  When the developer runs the database update command
  Then the command finishes without an error
  And the database structure is unchanged

@AC-7
Scenario: Saved data stays after a restart
  Given the app is running
  And the developer saved some data in PostgreSQL
  When the developer stops the app and starts it again
  Then the saved data is still there

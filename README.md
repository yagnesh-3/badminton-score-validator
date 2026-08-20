# Badminton Match Monitoring

This repository contains a small automated testing solution for monitoring badminton matches through the lifecycle:

```text
Scheduled -> Live -> Completed
```

The implementation uses Python and `pytest`. Deterministic validation remains the source of truth for match data, score rules, and status transitions.

## Requirements Covered

The automated tests and validators cover:

- Missing match ID.
- Missing Player/Team 1 or Player/Team 2 information.
- Identical participants on both sides.
- Unknown or invalid match statuses.
- A `Completed` match moving back to `Scheduled` or `Live`.
- A `Scheduled` match moving directly to `Completed`.
- Completed matches with missing scores.
- Completed matches with invalid final scores.
- Non-integer, negative, missing, or out-of-range score values.
- In-progress tied scores, which are valid while a match is `Live`.
- A `Live` match whose score has not changed between snapshots.
- Malformed match objects and invalid score collections.

## Running the Tests

Use the repository virtual environment on Windows:

```powershell
git clone https://github.com/yagnesh-3/badminton-score-validator.git
cd badminton-score-validator
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pytest
```

The validators return lists of human-readable errors. This makes them useful both in unit tests and at an API/service boundary.

## Implementation Structure

- [src/match_validator.py](src/match_validator.py): match fields, lifecycle transitions, completion prerequisites, and live score snapshot checks.
- [src/score_validator.py](src/score_validator.py): current-score validation rules.
- [tests/test_match_validator.py](tests/test_match_validator.py): match-level and live-update scenarios.
- [tests/test_score_validator.py](tests/test_score_validator.py): score-rule unit tests.
- [tests/test_status_transition.py](tests/test_status_transition.py): status transition matrix.
- [tests/test_data_driven.py](tests/test_data_driven.py) and [tests/test_negative_data.py](tests/test_negative_data.py): fixture-based regression coverage.

## Data Model

| Field | Type | Validation |
|---|---|---|
| `match_id` | string | Required, unique, immutable after creation |
| `player1` / `team1` | string or reference | Required and distinct from Player/Team 2 |
| `player2` / `team2` | string or reference | Required and distinct from Player/Team 1 |
| `start_time` | datetime | Required and stored as a date/time value |
| `status` | enum | `Scheduled`, `Live`, or `Completed` only |
| `score` | object | `{player1: integer, player2: integer}` |
| `version` | integer | Optimistic-locking counter |
| `created_at` / `updated_at` | datetime | Set by the server |

## Status Validation

Status should be represented as an enum at the frontend, API, and database boundaries. The frontend can prevent invalid choices and provide immediate feedback, but the API must repeat the check because frontend validation can be bypassed.

```python
VALID_STATUSES = {"Scheduled", "Live", "Completed"}

ALLOWED_TRANSITIONS = {
    "Scheduled": {"Scheduled", "Live"},
    "Live": {"Live", "Completed"},
    "Completed": {"Completed"},
}


def is_valid_transition(current_status, new_status):
    if current_status not in VALID_STATUSES:
        return False

    if new_status not in VALID_STATUSES:
        return False

    return new_status in ALLOWED_TRANSITIONS[current_status]
```

The transition must be checked against the status currently stored in the database, not only the status sent by the client. An invalid transition should return `409 Conflict` from the API.

Frontend example:

```javascript
function canChangeStatus(currentStatus, newStatus) {
  const allowedTransitions = {
    Scheduled: ["Scheduled", "Live"],
    Live: ["Live", "Completed"],
    Completed: ["Completed"],
  };

  return allowedTransitions[currentStatus]?.includes(newStatus) ?? false;
}

function onStatusChange(currentStatus, newStatus) {
  if (!canChangeStatus(currentStatus, newStatus)) {
    showError(`Cannot change status from ${currentStatus} to ${newStatus}`);
    return;
  }

  submitStatusUpdate(newStatus);
}
```

The UI should disable invalid status options, but disabling an option is not a security or data-integrity control by itself.

## Score and Match Validation

### Current score

- `score.player1` and `score.player2` must both exist.
- Both values must be integers and must not be negative.
- A live, in-progress score may be tied, for example `15-15`.
- Score values should be bounded at 30 as defense-in-depth.

Examples:

| Score | Result |
|---|---|
| `15-15` | Valid in-progress score |
| `21-18` | Valid score |
| `21-20` | Valid in-progress score |
| `30-29` | Valid score within the maximum |
| `31-20` | Invalid; score exceeds the cap |

### Score/status combinations

| Status | Expected score data |
|---|---|
| `Scheduled` | Score may be absent or empty before play starts |
| `Live` | A valid in-progress score should be recorded and monitored for updates |
| `Completed` | A valid final score is required |

## API Validation

Example endpoint:

```http
PATCH /api/matches/M001
Content-Type: application/json
If-Match: 7
```

```json
{
  "status": "Live",
  "score": {
    "player1": 15,
    "player2": 12
  }
}
```

The API should validate:

- Required and immutable `match_id`.
- Required, non-empty, distinct participants.
- Status enum values and the transition from the stored status.
- Score field types, required keys, non-negative values, and maximum values.
- Completion prerequisites, including a valid final score.
- The latest match version before writing an update.
- Authentication and authorization for users allowed to update matches.
- Idempotency for retried score-update requests.

Recommended responses:

| Condition | Response |
|---|---:|
| Malformed JSON or wrong top-level type | `400 Bad Request` |
| Missing or invalid field | `422 Unprocessable Entity` |
| Match does not exist | `404 Not Found` |
| Invalid status transition | `409 Conflict` |
| Stale version during update | `409 Conflict` |
| Unauthorized update | `403 Forbidden` |

Example error response:

```json
{
  "error": "VALIDATION_ERROR",
  "message": "Cannot move match from Completed to Scheduled",
  "field": "status",
  "current_status": "Completed",
  "requested_status": "Scheduled"
}
```

## JSON Schema Validation

JSON Schema can reject malformed payloads before business rules execute. It handles shape and type validation; application code is still needed for rules that depend on the previous database value, such as status transitions.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://example.test/schemas/match.json",
  "type": "object",
  "additionalProperties": false,
  "required": ["match_id", "player1", "player2", "status"],
  "properties": {
    "match_id": { "type": "string", "minLength": 1 },
    "player1": { "type": "string", "minLength": 1 },
    "player2": { "type": "string", "minLength": 1 },
    "start_time": { "type": "string", "format": "date-time" },
    "status": {
      "type": "string",
      "enum": ["Scheduled", "Live", "Completed"]
    },
    "score": { "$ref": "#/$defs/score" },
    "version": { "type": "integer", "minimum": 1 }
  },
  "$defs": {
    "score": {
      "type": "object",
      "additionalProperties": false,
      "required": ["player1", "player2"],
      "properties": {
        "player1": { "type": "integer", "minimum": 0, "maximum": 30 },
        "player2": { "type": "integer", "minimum": 0, "maximum": 30 }
      }
    }
  }
}
```

## MongoDB Validation

MongoDB is a reasonable example persistence layer for this document-shaped match data. A collection validator provides structural defense-in-depth even if a write bypasses the API.

```javascript
db.createCollection("matches", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["match_id", "player1", "player2", "start_time", "status", "version"],
      additionalProperties: false,
      properties: {
        match_id: { bsonType: "string", minLength: 1 },
        player1: { bsonType: "string", minLength: 1 },
        player2: { bsonType: "string", minLength: 1 },
        start_time: { bsonType: "date" },
        status: { enum: ["Scheduled", "Live", "Completed"] },
        score: {
          bsonType: ["object", "null"],
          required: ["player1", "player2"],
          properties: {
            player1: { bsonType: "int", minimum: 0, maximum: 30 },
            player2: { bsonType: "int", minimum: 0, maximum: 30 }
          }
        },
        version: { bsonType: "int", minimum: 1 },
        created_at: { bsonType: "date" },
        updated_at: { bsonType: "date" }
      }
    }
  },
  validationLevel: "strict",
  validationAction: "error"
});
```

Recommended indexes:

```javascript
db.matches.createIndex({ match_id: 1 }, { unique: true });
db.matches.createIndex({ status: 1, start_time: 1 });
db.matches.createIndex({ updated_at: 1 });
```

MongoDB validation should not be expected to compare the previous status to a requested status. That rule belongs in the service/domain layer.

## Concurrency and Audit History

Updates should target the expected current status and version together, not `match_id` alone:

```javascript
const result = await db.collection("matches").updateOne(
  {
    match_id: "M001",
    status: "Live",
    version: 7
  },
  {
    $set: {
      status: "Completed",
      updated_at: new Date()
    },
    $inc: { version: 1 }
  }
);

if (result.modifiedCount !== 1) {
  // Return 409: the version is stale or the transition is no longer valid.
}
```

The service should also:

- Store `created_at` and `updated_at` as database dates.
- Keep `match_id` immutable.
- Use participant IDs or references when players/teams are managed entities.
- Write status and score changes to an append-only `match_events` collection.
- Use a transaction when updating a match and writing its audit event together.
- Include actor, timestamp, previous value, new value, and request/event ID in each audit record.
- Use optimistic locking to prevent concurrent score updates from silently overwriting each other.

## Test Coverage and Further API Tests

In addition to the current unit and data-driven tests, a real service should add API and integration tests for:

- Successful create, read, and update flows.
- JSON Schema rejection of wrong types and unknown fields.
- Invalid transitions using the status currently stored in MongoDB.
- Duplicate match IDs.
- Missing or malformed JSON fields.
- Concurrent updates and stale `If-Match` versions.
- Authorization failures.
- Idempotent retries from clients.
- Stable, field-specific HTTP error responses.
- Database writes that bypass the service and violate collection validation.
- Audit events written with the match update.

## AI and LLM Use

For this small score validator, most requirements are already known and are best handled by deterministic rules. Using an LLM in the critical validation path would add latency, cost, and an unnecessary source of uncertainty. The system should not ask an AI model whether `21-18` is valid or whether `Completed -> Scheduled` is allowed; those decisions should remain in code, schemas, and database constraints.

AI/LLM assistance can still be useful in lower-risk, asynchronous workflows:

- **Failure clustering:** group recurring validation failures by likely cause, such as an integration mapping error or an invalid client release.
- **Unusual behavior detection:** identify patterns such as repeated score corrections, unusually long gaps between live updates, frequent status conflicts, or a high rate of completions missing game records.
- **Test generation:** propose new edge cases from historical failures and production payloads for a developer to review and turn into deterministic regression tests.
- **Failure analysis:** summarize audit events, request IDs, status changes, and validation errors to speed up investigation.
- **Monitoring summaries:** produce a human-readable daily report of matches with stale updates or repeated API/database validation failures.

The recommended design is:

1. Deterministic validators make the accept/reject decision.
2. The service emits structured logs, metrics, and audit events.
3. An asynchronous analysis job uses those records to detect patterns.
4. A human reviews suggested anomalies or generated tests.
5. Confirmed findings become ordinary code, schema, monitoring, or test changes.


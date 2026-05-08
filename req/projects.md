#### `DELETE /projects/:id`

Soft-deletes a project (`deletedAt` timestamp).

**Request**
```http
DELETE /projects/prj_q7w2?reason=Cancelled+by+publisher HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "id": "prj_q7w2",
  "name": "Eclipse",
  "deletedAt": "2026-05-01T11:00:00Z",
  "deletedBy": "usr_001",
  "deletionReason": "Cancelled by publisher",
  "scheduledPurgeAt": "2026-05-31T11:00:00Z",
  "restoreUrl": "/projects/prj_q7w2/restore",
  "auditEntryId": "aud_x9p4"
}
```

**Side effects**
- Creates snapshot in `studio_history`.
- Writes audit entry.
- Removes `projectId` from any user's `projectIds`.
- All `aux` data (sales, ledger, invoice queue, notes) is also soft-deleted.

#### `PATCH /projects/:id`

Partial update of project metadata. Used for icon picker, name changes, etc.

**Should NOT touch:** `rows`, `ledger`, `phases`, `phaseAssignment`, `masterBudget`, `greenlit*` fields.

**Request — multiple fields**
```http
PATCH /projects/prj_2k9l HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "name": "Covenant: Director's Cut",
  "targetReleaseDate": "2028-12",
  "platforms": ["Steam", "PS5", "PS6", "Xbox Series X|S", "Nintendo Switch 2"],
  "pointPerson": ["Alex Chen", "Sam Park", "Jamie Rivera"]
}
```

**Response — 200 OK**
```json
{
  "id": "prj_2k9l",
  "name": "Covenant: Director's Cut",
  "studio": "Fictions",
  "icon": "🗡️",
  "targetReleaseDate": "2028-12",
  "platforms": ["Steam", "PS5", "PS6", "Xbox Series X|S", "Nintendo Switch 2"],
  "pointPerson": ["Alex Chen", "Sam Park", "Jamie Rivera"],
  "updatedAt": "2026-05-01T11:30:00Z",
  "updatedBy": "usr_001",
  "auditEntryId": "aud_y3k7"
}
```

**Allowed fields:** `name`, `studio`, `icon`, `targetReleaseDate`, `platforms`, `pointPerson`, `multiCurrency`, `altCurrency`.

## Project Creation / Setup Wizard

The "+ New Project" button opens a chooser modal (`step === 0`) with three options. Each path produces a project with the same data shape; they differ only in how much the user fills in upfront.

### Three Creation Paths

**Path A — "Blank Project"**

Calls `createBlankProject()` directly. Uses `createDefaultProject()` (line 88) which produces a hard-coded seed: name = "Covenant", studio = "Fictions", 36-month timeline starting 2025-08, 9 default phases, **15 pre-seeded budget rows**, $9.75M of pre-filled contracted budget.

**Path B — "Demo Project"**

Calls `createTemplateProject()` — same as blank, but additionally pre-populates ledger entries, sales data, and notes so the user can explore every page with realistic data.

**Path C — "Setup Wizard" (4 steps)**

This is the only path with editable fields at creation time.

### Setup Wizard — Editable Fields by Step

#### Step 1 — Project Details

| Field | Type | Default | Notes |
|---|---|---|---|
| Project Name | Text | empty | **Required** — Next button disabled until set |
| Studio | Text | empty | Falls back to `studio.name` if left blank |
| Start Month | `<input type="month">` | Current month | Format: `YYYY-MM` |
| Duration (months) | Number | 36 | Clamped to `1..120` at finish |
| Multi-Currency toggle | Boolean | false | When on, reveals currency selector |
| Alt Currency | Dropdown | EUR | 20 options: EUR, GBP, JPY, CAD, AUD, CHF, CNY, KRW, BRL, MXN, SEK, NOK, DKK, PLN, CZK, INR, SGD, HKD, NZD, ZAR |
| Point Person(s) | Multi-select chips | empty | One chip per user in `studio.users[]` |
| Target Release Date | `<input type="month">` | empty | Optional |
| Platforms | Multi-select chips | empty | Sourced from `studio.platformOptions` |

**No calculated values on this step.**

#### Step 2 — Import Budget (optional)

| Field | Type | Default | Notes |
|---|---|---|---|
| Target Mode | Radio (3 options) | "both" | "Both (Live + Greenlit)" / "Live Only" / "Greenlit Only" |
| CSV Upload | File input | none | Optional; PapaParse-parsed |

**Heavy CSV parsing logic.** Auto-detects:
- **Month columns** — reads headers like "Aug-25", "Aug 25", "2025-08" → resolves to month keys
- **Label column** — finds column matching "role/title", "item", "cost item", "description", etc.
- **Department column** — looks for "department", "dept", "category"
- **Name column** — looks for "name", "person"
- **Section assignment** — when it sees ALL-CAPS section headers (e.g. "DEVELOPER FEES", "PORTING", "EXTERNAL"), it switches the current section context
- **Subsection assignment** — same pattern with "EMPLOYEE", "CONTRACTOR", "ONE-OFF" keywords

After parsing, `startDate` and `monthCount` get **auto-overridden** by what was found in the CSV (line 11585).

#### Step 3 — Contracted Budget (optional)

Six numeric inputs, all static, user-entered:

| Field | Type | Default | Feeds |
|---|---|---|---|
| Development Costs | Number | 0 | `masterBudget.developmentCosts` → P&L `devBudget`, Top Sheet, Master Budget page |
| Porting Costs | Number | 0 | `masterBudget.portingCosts` → P&L `portingBudget` |
| External Support Costs | Number | 0 | `masterBudget.externalCosts` → P&L `externalBudget` |
| Reserve | Number | 0 | `masterBudget.reserve` → P&L `reserveBudget` |
| Contingency | Number | 0 | `masterBudget.contingency` → P&L `contingencyBudget` |
| Marketing Costs | Number | 0 | `masterBudget.marketing` → Marketing Budget page contracted ceiling |

**One calculated field shown live:**

| Field | Source |
|---|---|
| Total Project Costs | `Σ all six values` — recomputed on every keystroke |

#### Step 4 — Review

**Read-only summary**, no editable fields.

| Calculated field | Source |
|---|---|
| Total Project Costs (banner) | Same `Σ masterBudget` formula |
| Imported items count | `setupWizard.importedRows.length` |

### What `finishWizardProject` Does (line 10443)

Calls `createDefaultProject()` first (gives 15-row default seed and 9 default phases) and then **overwrites specific fields** from the wizard:

**Captured directly from wizard:**
`name`, `studio`, `startDate`, `multiCurrency`, `altCurrency`, `pointPerson`, `platforms`, `targetReleaseDate`, `masterBudget`

**Calculated/derived at creation time:**

| Field | Formula |
|---|---|
| `monthCount` | `Math.max(1, Math.min(120, Number(w.monthCount) \|\| 36))` — clamp to 1–120 |
| `phaseAssignment` | `buildPhaseAssignment(p.phases, ms.map(m => m.key))` |
| `glStartDate` | Copy of `startDate` |
| `glMonthCount` | Copy of `monthCount` |
| `glPhases` | Deep copy of `phases` |
| `glPhaseAssignment` | Copy of `phaseAssignment` |

**The greenlit shadow data is initialized to mirror live exactly.**

**Conditional row handling for CSV imports:**

| `targetMode` | Effect on imported rows |
|---|---|
| `"both"` | `live = imported values`, `greenlit = copy of live` |
| `"greenlit"` | `greenlit = imported values`, `live = {}` |
| `"live"` | `live = imported values`, `greenlit = {}` |

### Endpoint

#### `POST /projects`

**Request — minimal (Blank Project)**
```http
POST /projects HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "studioId": "std_a8f3",
  "name": "Untitled Game",
  "template": "blank"
}
```

**Request — full wizard payload**
```http
POST /projects HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "studioId": "std_a8f3",
  "name": "Eclipse",
  "studio": "Fictions",
  "startDate": "2026-09",
  "monthCount": 36,
  "multiCurrency": true,
  "altCurrency": "GBP",
  "pointPerson": ["Alex Chen", "Sam Park"],
  "platforms": ["Steam", "PS5", "Xbox Series X|S"],
  "targetReleaseDate": "2029-09",
  "icon": "🌑",
  "masterBudget": {
    "developmentCosts": 7500000,
    "portingCosts": 800000,
    "externalCosts": 1200000,
    "reserve": 300000,
    "contingency": 1000000,
    "marketing": 600000
  },
  "importedRows": [
    {
      "sectionId": "devfees",
      "subsectionId": "employees",
      "meta": {
        "role": "Lead Programmer",
        "department": "Engineering",
        "name": "Pat Singh"
      },
      "live": {
        "2026-09": 18000,
        "2026-10": 18000,
        "2026-11": 18000
      }
    }
  ],
  "targetMode": "both"
}
```

**Response — 201 Created**
```json
{
  "id": "prj_q7w2",
  "studioId": "std_a8f3",
  "name": "Eclipse",
  "studio": "Fictions",
  "icon": "🌑",
  "startDate": "2026-09",
  "monthCount": 36,
  "multiCurrency": true,
  "altCurrency": "GBP",
  "pointPerson": ["Alex Chen", "Sam Park"],
  "platforms": ["Steam", "PS5", "Xbox Series X|S"],
  "targetReleaseDate": "2029-09",
  "masterBudget": {
    "developmentCosts": 7500000,
    "portingCosts": 800000,
    "externalCosts": 1200000,
    "reserve": 300000,
    "contingency": 1000000,
    "marketing": 600000
  },
  "phases": [
    { "id": "concept", "name": "Concept", "color": "#818cf8", "months": 3, "description": "" },
    { "id": "prototype", "name": "Prototype", "color": "#6366f1", "months": 4, "description": "" }
  ],
  "phaseAssignment": {
    "2026-09": "concept",
    "2026-10": "concept",
    "2026-11": "concept",
    "2026-12": "prototype"
  },
  "glStartDate": "2026-09",
  "glMonthCount": 36,
  "rows": [
    {
      "id": "row_n3kp",
      "sectionId": "devfees",
      "subsectionId": "employees",
      "meta": { "role": "Lead Programmer", "department": "Engineering", "name": "Pat Singh" },
      "live": { "2026-09": 18000, "2026-10": 18000, "2026-11": 18000 },
      "greenlit": { "2026-09": 18000, "2026-10": 18000, "2026-11": 18000 },
      "rates": {}
    }
  ],
  "greenlitVersion": 1,
  "greenlitDate": "2026-05-01",
  "greenlitLocked": true,
  "createdAt": "2026-05-01T10:30:00Z",
  "updatedAt": "2026-05-01T10:30:00Z",
  "createdBy": "usr_001"
}
```

**Notes**
- `template` accepts `"blank"`, `"demo"`, or `"wizard"` (default).
- Server clamps `monthCount` to 1–120, generates `phaseAssignment` from default phases, mirrors `live → greenlit` when `targetMode === "both"`, seeds default rows when `template === "blank"`.
- New project gets `greenlitVersion: 1` and `greenlitDate: today`.
- `Location` header set: `Location: /projects/prj_q7w2`.
- Should support `Idempotency-Key` header to prevent duplicate creation on double-clicks.

### Where the User Lands After Creation

`finishWizardProject` (line 10454) ends with `setActiveProjectId(pid)`. This drops the user into `<ProjectPanel projectId={pid} />`.

`ProjectPanel` initializes `view` state from `defaultView` prop, falling back to `"home"` (line 666). **The user lands on Project Home** (`view === "home"`).

### UX Gap — Recommended Routing

Instead of always landing on the (mostly empty) Home page, route based on wizard inputs:
- Wizard with CSV imported → land on **Budget Grid** (verify the import)
- Wizard with contracted budget filled → land on **P&L Projection** (model the deal)
- Blank Project → land on **Contracted Budget** with a setup prompt
- Demo Project → land on **Home** (current behavior)

Implementable client-side by passing `defaultView` to `ProjectPanel`.
### Gap Analysis (Setup Wizard)

- **Validation is minimal.** Only "Project Name" is required for advancement.
- **No phase editing in the wizard.** Always inherits 9-phase default.
- **No way to invite collaborators during creation.**
- **No project template selection beyond Demo.**
- **`createDefaultProject()` seed still uses "Covenant" / "Fictions" as defaults** — backend should not carry hardcoded names into production seeds.

---

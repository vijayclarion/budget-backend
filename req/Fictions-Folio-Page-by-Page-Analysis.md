# Fictions Folio — Page-by-Page Analysis

**Comprehensive technical analysis of every page in the Fictions Folio application, including editable fields, calculated fields, and complete REST API specifications with request/response samples.**

---

## Table of Contents

1. [Foundational Concepts](#foundational-concepts)
   - [Studio View vs Project View](#studio-view-vs-project-view)
   - [Greenlit vs Live Budgets](#greenlit-vs-live-budgets)
2. [Studio-Level Views](#studio-level-views)
   - [Portfolio](#portfolio)
   - [Project Creation / Setup Wizard](#project-creation--setup-wizard)
   - [Studio Insights](#studio-insights)
   - [Studio Sales](#studio-sales)
   - [Studio Social](#studio-social)
   - [Studio Admin](#studio-admin)
3. [Project Setup & Configuration](#project-setup--configuration)
   - [Project Home (post-creation landing)](#project-home-post-creation-landing)
   - [Contracted Budget / Master Budget](#contracted-budget--master-budget)
   - [Phases](#phases)
4. [Budget Management](#budget-management)
   - [Game Budget Grid](#game-budget-grid)
   - [P&L Projection](#pl-projection)
   - [Amendments Workflow](#amendments-workflow)
5. [Operational Financial Workflow](#operational-financial-workflow)
   - [Game Ledger / Marketing Ledger](#game-ledger--marketing-ledger)
   - [Reconciliation](#reconciliation)
   - [Invoice Queue](#invoice-queue)
6. [Sales & Analytics](#sales--analytics)
   - [Sales Dashboard](#sales-dashboard)
   - [Per-Platform Pages](#per-platform-pages)
   - [Sales Intelligence (Promos & Media)](#sales-intelligence-promos--media)
7. [Reporting Layer](#reporting-layer)
   - [Variance](#variance)
   - [Cost Reports / Insights](#cost-reports--insights)
   - [Rollup](#rollup)
   - [Payment Schedule](#payment-schedule)
   - [Top Sheet](#top-sheet)
8. [Content & Metadata Pages](#content--metadata-pages)
   - [Notes (Creative & Meeting)](#notes-creative--meeting)
   - [Documents](#documents)
   - [Milestones](#milestones)
   - [History & Audit](#history--audit)
9. [Developer Portal](#developer-portal)
10. [Settings & User Profile](#settings--user-profile)
11. [Cross-Cutting Concerns](#cross-cutting-concerns)

---

# Foundational Concepts

## Studio View vs Project View

The application is organized as a **studio managing multiple game projects** — like a parent company with several products in development. The code mirrors that with two distinct shells:

**Studio view** = the *outer* shell. It's where you land when you open the app. There is one studio per installation (e.g. "Fictions"), and inside it lives a portfolio of game projects. The studio shell handles things that belong to the company as a whole: the list of projects, who the users are, what each role can see, which sales platforms are configured, and cross-project rollups.

**Project view** = the *inner* shell. You enter it by clicking into a specific project from the studio's portfolio (e.g. "Covenant"). Now you're operating *inside* one game. Every budget cell, every ledger entry, every P&L scenario, every milestone — all of that lives at the project level. The 24+ project views (Home, Budget Grid, P&L, Ledger, Reconciliation, etc.) are all project-scoped.

### How They're Wired in Code

In `AppRouter` (line 11909), the default render is `<StudioApp />`. StudioApp shows the portfolio. When you click a project, StudioApp sets `activeProjectId` and mounts `<ProjectPanel projectId={...} />` — that's the project view. Hit "back" and you're in the studio shell again.

The studio has its own navigation (`studioView`: portfolio / insights / sales / social / admin). The project has its own navigation (`view`: home / budget / pnl / ledger / etc.). They never mix — you're either in one or the other.

### Storage Reflects the Hierarchy

| Storage key | Scope | Contains |
|---|---|---|
| `fcc_studio` | Studio (one record) | Studio name, user list, role-page matrix, project ID list |
| `fcc_proj_<id>` | One per project | All budget rows, phases, greenlit data, ledger, master budget, etc. |
| `fcc_aux_<id>` | One per project | Sales data, wishlists, invoice queue, notes, change log |

So the studio record is essentially a directory pointing at project records, plus the org-wide config. Each project record is self-contained.

### Why This Matters for the Backend

The two-tier model maps directly onto multi-tenancy. The brief says "Multi-tenant architecture: one studio can manage multiple game projects" — the studio is the tenant, projects are children of it. In Postgres terms: `studios`, `users` (belongs_to studio), `projects` (belongs_to studio), and then everything else (rows, ledger entries, amendments) belongs_to a project. SSO and permissions are scoped at the studio level; budgets and ledgers are scoped at the project level.

---

## Greenlit vs Live Budgets

These two terms come from the film/games industry and are the spine of how Fictions Folio thinks about budgets.

### Greenlit Budget — "the promise"

When a publisher decides to fund a game, they go through a **greenlight process**: producers present a P&L, a one-sheet, and a detailed budget; finance and executives review it; if approved, the budget is **greenlit**. That approved number becomes the contractual commitment — what the studio promised to deliver the game for. Once greenlit, the budget is **locked**. You cannot change it without going through a formal **amendment** workflow (the 3-checkbox-gated process).

In the data model: every budget row has a `greenlit: {monthKey: amount}` map. The aggregate of these is `greenlitAll`. The version is tracked as `greenlitVersion` (1, 2, 3...) — every approved amendment bumps it.

### Live Budget — "what's actually happening"

The live budget is the **current operational forecast**. It starts as a copy of greenlit, but producers update it constantly as reality unfolds: a contractor charges more than expected, a department gets cut, a phase slips. Live is freely editable by anyone with edit permissions; it doesn't need approval.

In the data model: every row also has a `live: {monthKey: amount}` map. Aggregate = `liveAll`.

### Why Both?

The whole financial discipline of the app is built around the **gap between live and greenlit**:

- **Variance** (`liveAll − greenlitAll`) tells you how much the project is drifting from its commitment.
- When variance exceeds 10%, the system surfaces an "Amendment Needed" prompt — the live forecast has drifted enough that you should formally re-baseline.
- The Payment Schedule shows this gap milestone-by-milestone so finance can see when cash needs will exceed what was approved.
- The P&L Projection always uses greenlit (the deal you're committing to) as the basis for break-even math.

**In short: greenlit is the contract, live is reality, variance is the gap between them.** Every page in the app is some flavor of comparing those two surfaces.

---

# Studio-Level Views

## Portfolio

**Location:** `studioView === "portfolio"` (lines 10535–10582 in StudioApp)

### Business Purpose

This is the **landing page when you open the app**. It's the project switcher and project lifecycle manager for the studio. From here a user can:

- See every project the studio owns at a glance
- Open one to enter its project view
- Create a new project (launches a setup wizard)
- Delete a project
- Customize how each project appears (icon/emoji)
- Edit the studio name itself

It's intentionally simple — a directory, not a dashboard. The cross-project analytics live on the separate **Studio Insights** and **Studio Sales** views.

### Editable Fields

**Header area:**
- Studio name (inline-editable when `editStudioName` is true)
- "+ New Project" button (gated by `perms.createProject`)
- Studio menu (hamburger): access to admin, history snapshots, AI assistant
- UI scale slider (`uiScale` 75–125%, persisted to `fcc_ui_scale`)

**Per-project card** (one card per entry in `allProjects[]`):
- Project icon (emoji from `EMOJI_CATS`, click to open `iconPickerProject` picker)
- Delete button (gated by `perms.deleteProject`) → opens `deleteConfirm` modal
- "Open" button → sets `activeProjectId`, which causes StudioApp to mount `ProjectPanel`

**Modals reachable from here:**
- Setup Wizard (`setupWizard` state) — launched by "+ New Project"
- Icon Picker (`iconPickerProject`) — emoji catalog with category tabs and search
- Delete Confirmation (`deleteConfirm`) — two-step destructive confirm
- Studio Settings / User Management (via the menu)

### Calculated Fields

| Field | Type | Source |
|---|---|---|
| `studio` | Static | Loaded from `fcc_studio` storage key on mount |
| `allProjects[]` | Derived | On mount, iterates `studio.projects` IDs, loads each `fcc_proj_<id>` |
| `projectCache` | Derived | Lazy-loaded full project records keyed by ID |
| `currentUser` | Static | Selected from `studio.users` at sign-in |
| `perms` | Derived | `DEFAULT_ROLES[currentUser.role].perms` |
| Per-card greenlit total | **Calculated** | `Σ row.greenlit[m.key]` across all rows × all months |
| Per-card live total | **Calculated** | Same formula on `row.live[m.key]` |
| Per-card variance | **Calculated** | `liveTotal − greenlitTotal` |
| Current phase per card | **Derived** | Finds month where `key + "-01" ≤ today`, then `project.phaseAssignment[mKey]` |
| Project icon | Static | `project.icon` (emoji string) |

### Important Behavioral Notes

**1. Loading is two-stage.** First the studio record loads. Then each project's full data loads sequentially in the background.

**2. The portfolio computes totals client-side per render.** With 100 rows × 36 months × 20 projects, that's 72,000 multiplications per render. Backend must expose pre-computed `GET /studios/:id/portfolio`.

**3. Project deletion is destructive.** Removes from `studio.projects`, deletes `fcc_proj_<id>` and `fcc_aux_<id>` keys.

**4. The setup wizard is multi-step.** Walks through name → start date → month count → seed defaults.

**5. Studio name edit writes immediately** to `fcc_studio` on blur.

**6. The "Open" action is the only way into the project shell.**

### Permissions

| Action | Permission required |
|---|---|
| View portfolio | All roles |
| Open a project | All roles, but filtered by `userProjects` assignment |
| Create new project | `perms.createProject` |
| Delete project | `perms.deleteProject` |
| Change project icon | Producer and above |
| Edit studio name | `perms.manageUsers` |

### Endpoints

#### `GET /studios/:id`

Returns the studio record — org-level metadata plus a list of project IDs the requester has access to.

**Request**
```http
GET /studios/std_a8f3 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "id": "std_a8f3",
  "name": "Fictions",
  "createdAt": "2025-08-12T14:22:00Z",
  "updatedAt": "2026-04-30T09:15:00Z",
  "users": [
    {
      "id": "usr_001",
      "name": "Alex Chen",
      "email": "alex@fictions.com",
      "role": "admin",
      "projectIds": null,
      "createdAt": "2025-08-12T14:22:00Z"
    },
    {
      "id": "usr_007",
      "name": "Jamie Rivera",
      "email": "jamie@fictions.com",
      "role": "developer",
      "projectIds": ["prj_2k9l"],
      "createdAt": "2026-01-04T10:00:00Z"
    }
  ],
  "rolePages": {
    "admin": null,
    "producer": ["home", "budget", "pnl", "onesheet", "amendments", "ledger", "reconcile"],
    "developer": ["home", "budget", "milestones", "invoices"]
  },
  "platforms": ["Steam", "PS5", "Xbox Series X|S", "Nintendo Switch", "Epic"],
  "platformOptions": ["Steam", "Epic", "PS5", "PS6", "Xbox Series X|S", "Nintendo Switch", "Nintendo Switch 2", "iOS", "Android", "Mac", "Linux"],
  "projectIds": ["prj_2k9l", "prj_x4mp", "prj_99ab"],
  "currentUser": {
    "id": "usr_001",
    "role": "admin",
    "permissions": {
      "editBudget": true,
      "editPhases": true,
      "manageUsers": true,
      "deleteProject": true,
      "approveAmendments": true
    }
  }
}
```

**Notes**
- `projectIds` is filtered by auth middleware. Admin sees all; developer sees only assigned.
- `rolePages: null` means "no page restriction." Array means "only these page IDs are visible."
- `currentUser` included so frontend can render permission-gated UI without separate `/me` round-trip.

#### `GET /studios/:id/portfolio`

Returns pre-computed per-project summaries.

**Request**
```http
GET /studios/std_a8f3/portfolio HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "computedAt": "2026-05-01T08:00:00Z",
  "projects": [
    {
      "id": "prj_2k9l",
      "name": "Covenant",
      "studio": "Fictions",
      "icon": "⚔️",
      "startDate": "2025-08",
      "monthCount": 36,
      "targetReleaseDate": "2028-08",
      "platforms": ["Steam", "PS5", "Xbox Series X|S"],
      "pointPerson": ["Alex Chen", "Jamie Rivera"],
      "summary": {
        "rowCount": 87,
        "ledgerEntryCount": 142,
        "greenlitVersion": 3,
        "greenlitDate": "2026-02-14",
        "greenlitTotal": 9750000,
        "liveTotal": 10215000,
        "variance": 465000,
        "variancePct": 4.77,
        "ledgerSpentToDate": 3120000,
        "currentPhase": {
          "id": "alpha",
          "name": "Alpha",
          "color": "#3730a3"
        },
        "elapsedMonths": 9,
        "currentMilestone": 9,
        "budgetHealth": "On Track",
        "amendmentNeeded": false,
        "pendingAmendments": 0,
        "pendingBudgetChanges": 1,
        "pendingInvoices": 3,
        "openMonths": 27
      },
      "createdAt": "2025-08-12T14:22:00Z",
      "updatedAt": "2026-04-30T17:42:00Z"
    }
  ]
}
```

**Notes**
- This endpoint powers the portfolio cards. Do NOT make frontend hit `GET /projects/:id` for each card.
- `budgetHealth` rule: "On Track" if `(spentToDate / greenlitTotal × 100) ≤ (elapsedMonths / monthCount × 100) + 5`, "Over Budget" if `> 100`, otherwise "At Risk".
- `amendmentNeeded`: `Math.abs(variancePct) > 10 && greenlitLocked`.
- Cache aggressively. Invalidate on writes to `rows`, `ledger`, or `masterBudget`.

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

#### `PATCH /studios/:id`

Partial update of studio-level metadata.

**Request — rename studio**
```http
PATCH /studios/std_a8f3 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "name": "Fictions Games"
}
```

**Request — update role-page matrix**
```http
PATCH /studios/std_a8f3 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "rolePages": {
    "admin": null,
    "producer": ["home", "budget", "pnl", "onesheet", "amendments", "ledger", "reconcile", "invoices", "milestones"],
    "support": ["home", "budget", "pnl", "ledger"],
    "finance": null,
    "developer": ["home", "budget", "milestones", "invoices"],
    "viewer": ["home", "dashboard", "insights"]
  }
}
```

**Response — 200 OK**
```json
{
  "id": "std_a8f3",
  "name": "Fictions Games",
  "platformOptions": ["Steam", "Epic", "GOG", "PS5", "PS6", "Xbox Series X|S", "Nintendo Switch", "Nintendo Switch 2", "iOS", "Android"],
  "rolePages": {
    "admin": null,
    "producer": ["home", "budget", "pnl", "onesheet", "amendments", "ledger", "reconcile", "invoices", "milestones"],
    "support": ["home", "budget", "pnl", "ledger"],
    "finance": null,
    "developer": ["home", "budget", "milestones", "invoices"],
    "viewer": ["home", "dashboard", "insights"]
  },
  "updatedAt": "2026-05-01T12:00:00Z",
  "updatedBy": "usr_001",
  "auditEntryId": "aud_z2m1"
}
```

**Allowed fields:** `name`, `platformOptions`, `rolePages`. User management belongs in dedicated `/studios/:id/users` endpoints.

### Authorization Middleware

Every endpoint runs through middleware:

```
1. Authentication       → valid bearer token? Identity established.
2. Studio membership    → does this user belong to studios/:id?
3. Permission check     → does the user's role grant the permission this endpoint requires?
4. Project filter       → for list endpoints, restrict the result to projects in the user's projectIds.
```

**Pseudocode for project-filter step:**

```python
def filter_projects(user, projects):
    if user.role in ("admin", "finance"):
        return projects
    if user.projectIds is None:
        return projects
    return [p for p in projects if p.id in user.projectIds]
```

### Gap Analysis (Portfolio)

- **No functional gap from the brief.** The portfolio is implied by "multi-tenant architecture."
- **Performance concern:** Client-side total recalculation per render won't scale past ~20 projects without server-side aggregation.
- **Missing soft-delete:** Project deletion should create a snapshot in studio history before purging — currently it doesn't.
- **Per-user project visibility:** Backend must enforce project-level access at the API layer, not in the UI.

---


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

## Studio Insights

Cross-project rollup. Aggregates every project in the studio into one financial dashboard.

### Editable Fields

**None.** Pure aggregation view.

### Calculated Fields

#### Top KPIs

| Field | Formula |
|---|---|
| `totalProjects` | `allProjects.length` |
| `activeProjects` | Count where `today` falls between `startDate` and `start + monthCount` |
| `totalGreenlit` | `Σ projects.Σ row.greenlit[m.key]` across all projects |
| `totalLive` | `Σ projects.Σ row.live[m.key]` |
| `totalLedgerSpent` | `Σ projects.Σ ledger[].totalBilled` |
| `totalVariance` | `totalLive − totalGreenlit` |
| `totalVariancePct` | `(totalVariance / totalGreenlit) × 100` |

#### Per-Project Breakdown

| Field | Formula |
|---|---|
| `projectGreenlit` | `Σ row.greenlit[m.key]` |
| `projectLive` | `Σ row.live[m.key]` |
| `projectSpent` | `Σ ledger[].totalBilled` |
| `projectVariance` | `live − greenlit` |
| `projectHealth` | `pctSpent ≤ pctElapsed + 5%` → "On Track"; `pctSpent > 100%` → "Over Budget"; else "At Risk" |
| `projectPhase` | `phaseFor(currentMonth)` |

#### Portfolio Health

| Field | Formula |
|---|---|
| `onTrackCount` | Count of projects where `health === "On Track"` |
| `atRiskCount` | Count where `health === "At Risk"` |
| `overBudgetCount` | Count where `health === "Over Budget"` |
| `pendingAmendmentsTotal` | `Σ projects.amendments.filter(s === "submitted").length` |
| `pendingInvoicesTotal` | `Σ projects.invoiceQueue.filter(s === "pending").length` |

#### Cross-Project Charts

| Field | Formula |
|---|---|
| `monthlyBurnByProject[]` | Per month: `{month, [projectId]: monthBurn}` for stacked bar chart |
| `cumulativeStudioBurn[]` | Running sum across projects over time |
| `groupSpendBreakdown[]` | Aggregate by group across studio |

### Endpoint

#### `GET /studios/:id/insights`

**Request**
```http
GET /studios/std_a8f3/insights HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Optional query parameters**
- `from` / `to` — date range filter
- `projectIds` — array filter (analyze a subset)
- `currency` — `usd` (default) or `native`

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "computedAt": "2026-05-01T23:50:00Z",
  "summary": {
    "totalProjects": 6,
    "activeProjects": 4,
    "completedProjects": 1,
    "preProductionProjects": 1,
    "totalGreenlitBudget": 32850000,
    "totalLiveBudget": 34250000,
    "totalLedgerSpent": 8420000,
    "totalVariance": 1400000,
    "totalVariancePct": 4.26,
    "totalRowCount": 412,
    "totalLedgerEntries": 894
  },
  "portfolioHealth": {
    "onTrack": 3,
    "atRisk": 2,
    "overBudget": 1,
    "pendingAmendments": 4,
    "pendingInvoices": 12,
    "pendingBudgetChanges": 8
  },
  "byProject": [
    {
      "id": "prj_2k9l",
      "name": "Covenant",
      "icon": "⚔️",
      "phase": { "id": "alpha", "name": "Alpha", "color": "#3730a3" },
      "elapsedMonths": 9,
      "totalMonths": 36,
      "greenlit": 9750000,
      "live": 10215000,
      "spent": 1652340,
      "variance": 465000,
      "variancePct": 4.77,
      "health": "On Track"
    }
  ],
  "byGroup": [
    {
      "id": "devcosts",
      "name": "Development Costs",
      "color": "#6366f1",
      "totalLive": 21420000,
      "totalGreenlit": 20800000,
      "pctOfTotal": 62.54
    }
  ],
  "monthlyBurn": [
    {
      "month": "2026-04",
      "byProject": { "prj_2k9l": 312000, "prj_x4mp": 142000, "prj_99ab": 240000 },
      "total": 694000
    }
  ],
  "cumulativeBurn": [
    { "month": "2026-04", "total": 8420000 }
  ]
}
```

**Notes**
- TTL of 5 minutes. Invalidate on any project-level write.
- For studios with many projects, consider materialized view that's incrementally maintained.

### Permissions

| Endpoint | Required permission |
|---|---|
| `GET /studios/:id/insights` | studio member |

---

## Studio Sales

Cross-project sales rollup. Same shape as project-level Sales Dashboard but aggregated.

### Editable Fields

**None.** Read-only aggregation.

### Calculated Fields

| Field | Formula |
|---|---|
| `studioTotalRevenue` | `Σ projects.Σ salesData[].revenue` |
| `studioTotalUnits` | `Σ projects.Σ salesData[].units` |
| `studioTotalWishlists` | `Σ projects.Σ salesData[].wishlists + wishlistData[].adds` |
| Per-project sales | Each project's totals |
| `byPlatformAcrossPortfolio` | Group-by platform across all sales rows |
| `topGrossing[]` | Projects sorted by revenue descending |
| `topByUnits[]` | Projects sorted by units descending |
| `byMonth` | Same time-series as project-level, unioned across projects |
| `byRegion` | Aggregated across all projects |
| Per-project ROI | `(projectRevenue − projectGreenlit) / projectGreenlit × 100` |
| Studio ROI | `(studioTotalRevenue − studioGreenlit) / studioGreenlit × 100` |

### Endpoint

#### `GET /studios/:id/sales`

**Request**
```http
GET /studios/std_a8f3/sales?from=2026-01-01&to=2026-04-30 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "filters": { "from": "2026-01-01", "to": "2026-04-30", "platform": null },
  "summary": {
    "totalRevenue": 4287340,
    "totalUnits": 124820,
    "totalWishlists": 248920,
    "totalRefunds": 2480,
    "studioROI": -86.95,
    "totalGreenlitInvested": 32850000
  },
  "byProject": [
    {
      "id": "prj_2k9l",
      "name": "Covenant",
      "icon": "⚔️",
      "revenue": 3245890,
      "units": 87421,
      "wishlists": 142350,
      "refunds": 1842,
      "roi": -66.71,
      "greenlit": 9750000,
      "releaseStatus": "released"
    }
  ],
  "byPlatform": [
    { "platform": "steam", "revenue": 2640200, "units": 78420, "pctRev": 61.59 },
    { "platform": "playstation", "revenue": 920140, "units": 25340, "pctRev": 21.46 }
  ],
  "monthly": [
    {
      "month": "2026-04",
      "total": 980340,
      "units": 28230,
      "byProject": { "prj_2k9l": 745890, "prj_99ab": 234450 }
    }
  ],
  "byRegion": [
    { "region": "United States", "revenue": 1842500, "units": 51240 }
  ],
  "topGrossing": [
    { "id": "prj_2k9l", "name": "Covenant", "revenue": 3245890 }
  ]
}
```

### Permissions

| Endpoint | Required permission |
|---|---|
| `GET /studios/:id/sales` | studio member |

---

## Studio Social

Community/marketing signals. The prototype uses **placeholder data** — it's a stub for a future feature.

### Editable Fields

In current prototype: **none**.

For production:

| Field | Type | Storage |
|---|---|---|
| Social account configuration (per platform) | `{platform, handle, apiKey, enabled}` | `studio.socialAccounts[]` |
| Tracked subreddits / hashtags | Array | `studio.socialTracking` |
| Sentiment dashboard date range | Date range | UI state |

### Calculated Fields

| Field | Formula |
|---|---|
| `followerCounts` per platform | Pulled from each platform's API |
| `followerGrowth` (week-over-week) | `(thisWeek − lastWeek) / lastWeek × 100` |
| `mentionVolume` | Total mentions across tracked terms |
| `sentimentScore` | Weighted average from sentiment analysis service |
| `topPosts[]` | Posts ranked by engagement |
| `engagementRate` per platform | `(likes + comments + shares) / impressions × 100` |
| Per-game breakdown | Same metrics scoped to game-specific channels |

### Endpoints

#### `GET /studios/:id/social`

**Request**
```http
GET /studios/std_a8f3/social?from=2026-04-01&to=2026-04-30 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "filters": { "from": "2026-04-01", "to": "2026-04-30" },
  "summary": {
    "totalFollowers": 248920,
    "weeklyGrowth": 2.4,
    "totalMentions": 14820,
    "avgSentiment": 0.72,
    "topPlatform": "twitter"
  },
  "byPlatform": [
    {
      "platform": "twitter",
      "handle": "@FictionsGames",
      "followers": 84200,
      "growth": 3.1,
      "mentions": 8420,
      "engagement": 4.2,
      "sentiment": 0.68
    },
    {
      "platform": "discord",
      "serverId": "discord_n7p2",
      "members": 42800,
      "growth": 5.8,
      "messagesSent": 18200,
      "activeMembers": 8420
    }
  ],
  "topMentions": [
    {
      "platform": "twitter",
      "url": "https://twitter.com/...",
      "author": "@some_user",
      "content": "...",
      "engagement": 8420,
      "sentiment": 0.92,
      "timestamp": "2026-04-22T18:30:00Z"
    }
  ],
  "byGame": [
    {
      "projectId": "prj_2k9l",
      "name": "Covenant",
      "totalMentions": 8420,
      "sentiment": 0.78,
      "growth": 12.4
    }
  ]
}
```

#### `PATCH /studios/:id/social/accounts`

**Request**
```http
PATCH /studios/std_a8f3/social/accounts HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "accounts": [
    {
      "platform": "twitter",
      "handle": "@FictionsGames",
      "enabled": true
    },
    {
      "platform": "discord",
      "serverId": "discord_n7p2",
      "enabled": true
    }
  ]
}
```

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "accounts": [
    {
      "platform": "twitter",
      "handle": "@FictionsGames",
      "enabled": true,
      "connectedAt": "2026-05-01T23:55:00Z",
      "lastSyncedAt": "2026-05-01T23:58:00Z"
    }
  ],
  "auditEntryId": "aud_w3x4"
}
```

### Permissions

| Endpoint | Required permission |
|---|---|
| `GET /studios/:id/social` | studio member |
| `PATCH /studios/:id/social/accounts` | `manageUsers` |

**Production note:** Building this requires API integrations with each social platform (OAuth flows, rate limits, token management), a sentiment analysis service, and a background job system. It's effectively a sub-product. The brief acknowledges this is "future scope."

---

## Studio Admin

Where users, roles, project access, and platform options are managed.

### Editable Fields

#### User Management (per user)

| Field | Type | Default | Storage path |
|---|---|---|---|
| Name | Text | "" | `user.name` |
| Email | Email | "" | `user.email` (production-only) |
| Role | Dropdown | "support" | `user.role` (one of `admin`, `producer`, `support`, `finance`, `developer`, `viewer`) |
| Project access | Multi-select / "All" | `null` (= all) | `user.projectIds` |
| Active flag | Boolean | true | `user.active` (production) |

#### Role-Page Visibility Matrix

| Field | Type | Storage path |
|---|---|---|
| Per-role page visibility | Array of view IDs | `studio.rolePages[role]` (`null` = all pages) |

#### Platform Options

| Field | Type | Storage path |
|---|---|---|
| Platform list | Array of strings | `studio.platformOptions[]` |
| Default platform set on new projects | Array | `studio.defaultPlatforms[]` (production) |

#### Page-Level Actions

| Action | Effect |
|---|---|
| Add User | Opens user creation modal |
| Delete User | Removes user; confirmation prompt |
| Assign User to Projects | Opens multi-select modal |
| Edit Role-Page Matrix | Per-role-per-page checkbox grid |
| Add / Remove Platform | Updates `studio.platformOptions[]` |

### Calculated Fields

| Field | Formula |
|---|---|
| User count by role | `Σ users.filter(u => u.role === r)` per role |
| Active user count | `Σ users.filter(u => u.active)` |
| User's project count | `u.projectIds === null ? "All" : u.projectIds.length` |
| Pending invitations | Count from portal invitations table |
| Recently active | Users with `lastLoginAt` within last 30 days |

### Endpoints

#### `GET /studios/:id/users`

**Request**
```http
GET /studios/std_a8f3/users HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "summary": {
    "totalUsers": 12,
    "activeUsers": 10,
    "byRole": {
      "admin": 2,
      "producer": 4,
      "support": 2,
      "finance": 2,
      "developer": 2,
      "viewer": 0
    }
  },
  "users": [
    {
      "id": "usr_001",
      "name": "Alex Chen",
      "email": "alex@fictions.com",
      "role": "admin",
      "active": true,
      "projectIds": null,
      "projectAccess": "all",
      "createdAt": "2025-08-12T14:22:00Z",
      "lastLoginAt": "2026-05-01T09:00:00Z",
      "permissions": {
        "editBudget": true,
        "editPhases": true,
        "editLedger": true,
        "editSales": true,
        "editNotes": true,
        "editSettings": true,
        "manageUsers": true,
        "approveAmendments": true,
        "approveInvoices": true,
        "approveBudgetChanges": true,
        "createProject": true,
        "deleteProject": true,
        "deleteRows": true,
        "importCSV": true,
        "submitInvoices": true
      }
    }
  ]
}
```

#### `POST /studios/:id/users`

**Request**
```http
POST /studios/std_a8f3/users HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "name": "Devon Lee",
  "email": "devon@fictions.com",
  "role": "producer",
  "projectIds": ["prj_2k9l", "prj_x4mp"],
  "sendInvitationEmail": true
}
```

**Response — 201 Created**
```json
{
  "id": "usr_y5z6",
  "name": "Devon Lee",
  "email": "devon@fictions.com",
  "role": "producer",
  "active": true,
  "projectIds": ["prj_2k9l", "prj_x4mp"],
  "createdAt": "2026-05-02T00:00:00Z",
  "createdBy": "Alex Chen",
  "invitationSent": true,
  "invitationExpiresAt": "2026-05-09T00:00:00Z",
  "auditEntryId": "aud_a1b2"
}
```

#### `PATCH /studios/:id/users/:userId`

**Request — change role**
```http
PATCH /studios/std_a8f3/users/usr_y5z6 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "role": "support"
}
```

**Request — update project access**
```http
PATCH /studios/std_a8f3/users/usr_y5z6 HTTP/1.1
Content-Type: application/json

{
  "projectIds": ["prj_2k9l", "prj_x4mp", "prj_99ab"]
}
```

**Request — deactivate**
```http
PATCH /studios/std_a8f3/users/usr_y5z6 HTTP/1.1
Content-Type: application/json

{
  "active": false
}
```

**Response — 200 OK**
```json
{
  "id": "usr_y5z6",
  "name": "Devon Lee",
  "role": "support",
  "active": false,
  "projectIds": ["prj_2k9l", "prj_x4mp", "prj_99ab"],
  "updatedAt": "2026-05-02T00:15:00Z",
  "auditEntryId": "aud_c3d4"
}
```

**Notes**
- `projectIds: null` reverts to "all projects."
- Cannot deactivate the last admin in the studio (return `409`).

#### `DELETE /studios/:id/users/:userId`

**Request**
```http
DELETE /studios/std_a8f3/users/usr_y5z6 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "deletedUserId": "usr_y5z6",
  "deletedAt": "2026-05-02T00:30:00Z",
  "auditEntryRetention": "preserved",
  "auditEntryId": "aud_e5f6"
}
```

**Notes**
- Audit entries denormalize user's name and role at time of action — audit history stays intact.
- Production should prefer **deactivation** over deletion. Add `?hard=true` for actual deletion.
- Cannot delete the last admin.

#### `POST /studios/:id/users/:userId/reset-password`

**Request**
```http
POST /studios/std_a8f3/users/usr_y5z6/reset-password HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "userId": "usr_y5z6",
  "resetTokenSent": true,
  "expiresAt": "2026-05-02T01:00:00Z"
}
```

#### `POST /studios/:id/users/:userId/resend-invitation`

**Response — 200 OK**
```json
{
  "userId": "usr_y5z6",
  "invitationResent": true,
  "newExpiresAt": "2026-05-09T00:30:00Z"
}
```

#### `GET /studios/:id/role-permissions`

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "roles": [
    {
      "id": "admin",
      "name": "Admin",
      "description": "Full access to everything.",
      "permissions": {
        "editBudget": true,
        "editPhases": true,
        "editLedger": true,
        "editSales": true,
        "editNotes": true,
        "editSettings": true,
        "manageUsers": true,
        "approveAmendments": true,
        "approveInvoices": true,
        "approveBudgetChanges": true,
        "createProject": true,
        "deleteProject": true,
        "deleteRows": true,
        "importCSV": true,
        "submitInvoices": true
      }
    },
    {
      "id": "producer",
      "name": "Producer",
      "description": "Manages day-to-day operations of assigned projects.",
      "permissions": {
        "editBudget": true,
        "editPhases": true,
        "editLedger": true,
        "editNotes": true,
        "createProject": true,
        "submitInvoices": true,
        "importCSV": true
      }
    },
    {
      "id": "support",
      "name": "Support",
      "description": "Read access plus the ability to add notes and view financials.",
      "permissions": {
        "editNotes": true
      }
    },
    {
      "id": "finance",
      "name": "Finance",
      "description": "Approves financial changes and manages reconciliation.",
      "permissions": {
        "editLedger": true,
        "approveAmendments": true,
        "approveInvoices": true,
        "approveBudgetChanges": true,
        "deleteProject": true
      }
    },
    {
      "id": "developer",
      "name": "Developer",
      "description": "External developers — submit changes and invoices for review.",
      "permissions": {
        "submitBudgetChanges": true,
        "submitInvoices": true,
        "viewBudget": true,
        "viewMilestones": true
      }
    },
    {
      "id": "viewer",
      "name": "Viewer",
      "description": "Read-only access for stakeholders.",
      "permissions": {}
    }
  ]
}
```

#### `GET /studios/:id/role-pages`

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "rolePages": {
    "admin": null,
    "producer": null,
    "support": ["home", "dashboard", "insights", "variance", "notes_creative", "notes_meeting"],
    "finance": null,
    "developer": ["home", "budget", "milestones", "invoices"],
    "viewer": ["home", "dashboard", "insights", "variance"]
  },
  "availablePages": [
    { "id": "home", "name": "Home" },
    { "id": "dashboard", "name": "Dashboard" },
    { "id": "budget", "name": "Game Budget" },
    { "id": "master_budget", "name": "Contracted Budget" },
    { "id": "phases", "name": "Phases" },
    { "id": "milestones", "name": "Milestones" },
    { "id": "pnl", "name": "P&L Projection" },
    { "id": "onesheet", "name": "One Sheet" },
    { "id": "amendments", "name": "Amendments" },
    { "id": "rollup", "name": "Rollup" },
    { "id": "payment", "name": "Payment Schedule" },
    { "id": "variance", "name": "Variance" },
    { "id": "insights", "name": "Insights" },
    { "id": "ledger", "name": "Game Ledger" },
    { "id": "mktg_ledger", "name": "Marketing Ledger" },
    { "id": "ledger_topsheet", "name": "Top Sheet" },
    { "id": "reconcile", "name": "Reconciliation" },
    { "id": "invoices", "name": "Invoice Queue" },
    { "id": "sales", "name": "Sales Dashboard" },
    { "id": "sales_steam", "name": "Steam Sales" },
    { "id": "notes_creative", "name": "Creative Notes" },
    { "id": "notes_meeting", "name": "Meeting Notes" },
    { "id": "documents", "name": "Documents" },
    { "id": "history", "name": "History" }
  ]
}
```

#### `PATCH /studios/:id/role-pages`

**Request**
```http
PATCH /studios/std_a8f3/role-pages HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "rolePages": {
    "support": ["home", "dashboard", "insights", "variance", "notes_creative", "notes_meeting", "ledger"],
    "viewer": ["home", "dashboard", "insights", "variance", "ledger_topsheet"]
  }
}
```

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "rolePages": {
    "admin": null,
    "producer": null,
    "support": ["home", "dashboard", "insights", "variance", "notes_creative", "notes_meeting", "ledger"],
    "finance": null,
    "developer": ["home", "budget", "milestones", "invoices"],
    "viewer": ["home", "dashboard", "insights", "variance", "ledger_topsheet"]
  },
  "updatedAt": "2026-05-02T00:45:00Z",
  "auditEntryId": "aud_g7h8"
}
```

#### `PATCH /studios/:id/platform-options`

**Request**
```http
PATCH /studios/std_a8f3/platform-options HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "platformOptions": [
    "Steam", "Epic", "GOG",
    "PS5", "PS6",
    "Xbox Series X|S",
    "Nintendo Switch", "Nintendo Switch 2",
    "iOS", "Android"
  ],
  "defaultPlatforms": ["Steam", "PS5", "Xbox Series X|S"]
}
```

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "platformOptions": ["Steam", "Epic", "GOG", "PS5", "PS6", "Xbox Series X|S", "Nintendo Switch", "Nintendo Switch 2", "iOS", "Android"],
  "defaultPlatforms": ["Steam", "PS5", "Xbox Series X|S"],
  "updatedAt": "2026-05-02T00:50:00Z",
  "auditEntryId": "aud_i9j0"
}
```

### Permissions Summary (Admin)

| Endpoint | Required permission |
|---|---|
| `GET /users` | `manageUsers` |
| `POST /users` | `manageUsers` |
| `PATCH /users/:id` | `manageUsers` |
| `DELETE /users/:id` | `manageUsers` (cannot delete last admin) |
| `POST /users/:id/reset-password` | `manageUsers` OR self |
| `POST /users/:id/resend-invitation` | `manageUsers` |
| `GET /role-permissions` | studio member |
| `GET /role-pages` | studio member |
| `PATCH /role-pages` | `manageUsers` |
| `PATCH /platform-options` | `manageUsers` |

---


# Project Setup & Configuration

## Project Home (post-creation landing)

This is where users land after creating a project (default `view === "home"`). It's a dense KPI dashboard.

### What Renders for a Brand-New Project

For a freshly-created project (no spend, no ledger, possibly no live forecasts):

| KPI / Card | What it shows |
|---|---|
| Header phase indicator | "Concept" (the first default phase) |
| Milestone counter | "Milestone 0 of 36" or 1+ if today is past start date |
| Budget Health pill | "On Track" (green) — `pctComplete = 0` |
| Contracted Budget card | `Σ masterBudget` if wizard collected it |
| Greenlit Budget card | `greenlitAll` — $0 if no rows have greenlit values yet |
| Live Budget card | `liveAll` — $0 if rows are empty |
| Ledger Spent to Date | $0 |
| Remaining | `greenlitAll − 0` |
| Variance | $0 |
| Budget Consumption bar | 0% |
| Monthly Spend chart | Flat empty chart |
| Project Snapshot | Real values: phase, milestone, ledger entries (0), GL versions (1) |
| Sales Overview card | "No sales data uploaded" empty state |
| Recent Notes card | "No notes yet" empty state |
| Current Milestone card | "No milestone data yet" |

### Recommended UX Improvement

Instead of always landing on Home, route based on what wizard captured:
- CSV imported → Budget Grid
- Contracted budget filled → P&L Projection
- Blank → Contracted Budget
- Demo → Home (current behavior)

---

## Contracted Budget / Master Budget

(`view === "master_budget"`) — the simplest financial page. One form with **six numeric inputs**.

### Editable Fields

| Field | Type | Default | Storage path |
|---|---|---|---|
| Development Costs | Integer (USD) | 6,000,000 | `project.masterBudget.developmentCosts` |
| Porting Costs | Integer (USD) | 600,000 | `project.masterBudget.portingCosts` |
| External Support Costs | Integer (USD) | 1,400,000 | `project.masterBudget.externalCosts` |
| Reserve | Integer (USD) | 250,000 | `project.masterBudget.reserve` |
| Contingency | Integer (USD) | 1,000,000 | `project.masterBudget.contingency` |
| Marketing Costs | Integer (USD) | 500,000 | `project.masterBudget.marketing` |

Inline-editable: click value, type, blur to save. Strips non-numeric: `String(value).replace(/[^0-9.-]/g, "")`.

Plus an **Export** button (top-right) for HTML/PDF export.

### Calculated Fields

| Field | Formula |
|---|---|
| **Game Budget** (subtotal) | `developmentCosts + portingCosts + externalCosts` |
| **Total Project Costs** (KPI banner) | `Σ all six values` |
| **Grid total** (per line, three lines only) | `Σ row.live[m.key]` for all rows in linked group, across all months |
| **Variance** (per line, three lines only) | `gridValue − contractedValue` |
| **Percentage of total** (per line) | `contractedValue / totalProjectCosts × 100` |

**Grid-link mapping is hardcoded** (lines 3695–3702):
```
Development Costs   → group "devcosts"
Porting Costs       → group "porting"
External Support    → group "external"
Reserve             → no link
Contingency         → no link
Marketing Costs     → no link (links to Marketing Budget page instead)
```

Reserve, Contingency, and Marketing have no grid comparison.

### Endpoints

#### `GET /projects/:id/master-budget`

**Request**
```http
GET /projects/prj_2k9l/master-budget HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "masterBudget": {
    "developmentCosts": 6000000,
    "portingCosts": 600000,
    "externalCosts": 1400000,
    "reserve": 250000,
    "contingency": 1000000,
    "marketing": 500000
  },
  "computed": {
    "gameBudget": 8000000,
    "totalProjectCosts": 9750000,
    "lines": [
      {
        "key": "developmentCosts",
        "label": "Development Costs",
        "contracted": 6000000,
        "gridGroup": "devcosts",
        "gridLiveTotal": 6240000,
        "variance": 240000,
        "pctOfTotal": 61.54
      },
      {
        "key": "portingCosts",
        "label": "Porting Costs",
        "contracted": 600000,
        "gridGroup": "porting",
        "gridLiveTotal": 580000,
        "variance": -20000,
        "pctOfTotal": 6.15
      },
      {
        "key": "externalCosts",
        "label": "External Support Costs",
        "contracted": 1400000,
        "gridGroup": "external",
        "gridLiveTotal": 1395000,
        "variance": -5000,
        "pctOfTotal": 14.36
      },
      {
        "key": "reserve",
        "label": "Reserve",
        "contracted": 250000,
        "gridGroup": null,
        "gridLiveTotal": null,
        "variance": null,
        "pctOfTotal": 2.56
      },
      {
        "key": "contingency",
        "label": "Contingency",
        "contracted": 1000000,
        "gridGroup": null,
        "gridLiveTotal": null,
        "variance": null,
        "pctOfTotal": 10.26
      },
      {
        "key": "marketing",
        "label": "Marketing Costs",
        "contracted": 500000,
        "gridGroup": null,
        "gridLiveTotal": null,
        "variance": null,
        "pctOfTotal": 5.13
      }
    ]
  },
  "updatedAt": "2026-04-30T16:22:00Z"
}
```

#### `PATCH /projects/:id/master-budget`

**Request**
```http
PATCH /projects/prj_2k9l/master-budget HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "developmentCosts": 6500000,
  "marketing": 600000
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "masterBudget": {
    "developmentCosts": 6500000,
    "portingCosts": 600000,
    "externalCosts": 1400000,
    "reserve": 250000,
    "contingency": 1000000,
    "marketing": 600000
  },
  "computed": {
    "gameBudget": 8500000,
    "totalProjectCosts": 10350000
  },
  "updatedAt": "2026-05-01T13:00:00Z",
  "updatedBy": "usr_001",
  "auditEntryId": "aud_b4n9"
}
```

**Notes**
- One audit entry per field changed.
- Permission: `editSettings`.
- All values must be `>= 0` integers.
- Does **not** modify the grid. Master Budget is separate planning surface.

---

## Phases

Phases are managed in two parallel timelines — **Live Phases** and **Greenlit Phases** — each with the same fields. Mode toggle at the top (`phaseMode` state).

### Editable Fields

**Per-phase, editable fields:**

| Field | Type | Default | Storage path |
|---|---|---|---|
| Color | Hex color (color picker) | from default palette | `phase.color` |
| Name | Text | "Concept" / "Prototype" / etc. | `phase.name` |
| Months (duration) | Integer ≥ 0 | 3, 4, 3, 5, 8, 5, 4, 3, 1 (defaults) | `phase.months` |
| Description | Multiline text | "" | `phase.description` |
| Order | Implicit (drag-to-reorder) | Default order | Index in `phases[]` array |

**Per-phase, page-level actions:**
- Drag handle: reorders phases
- Expand/collapse: UI-only
- Delete: removes the phase. Disabled when only 1 phase remains
- Add Phase button: creates new phase named "New Phase" with 1 month

**Mode-specific:**
- **Sync from Live → Greenlit** (or reverse): copies all phases after confirmation
- **Lock/Unlock Phases** (Greenlit only): toggles `glPhasesUnlocked`

### Calculated Fields

| Field | Formula |
|---|---|
| **Total Allocated months** | `Σ phases[].months` |
| **Remaining** | `project.monthCount − totalAllocated` |
| **Allocation status** | "Unallocated N months" / "N months over" / OK |
| **Per-phase Start Month** | Cursor-walked: phase 1 starts at `ms[0]`; phase N starts at `ms[Σ phases[0..N-1].months]` |
| **Per-phase End Month** | `ms[startIdx + months − 1]` |
| **Per-phase Live Budget** | `Σ grandTotal("live", m.key)` for months in the phase's index range |
| **`phaseAssignment` map** | `{monthKey: phaseId}` map built by walking phases in order |
| **Visual timeline bar widths** | `phase.months / project.monthCount × 100%` |

**The crucial derived structure is `phaseAssignment`.** Auto-rebuilt every time phases or month count change (`buildPhaseAssignment`, line 81). Read by Payment Schedule, Insights, Reports, Milestones, Phase Rollup.

### Endpoints

#### `GET /projects/:id/phases`

**Request**
```http
GET /projects/prj_2k9l/phases HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "monthCount": 36,
  "startDate": "2025-08",
  "live": {
    "phases": [
      {
        "id": "concept",
        "name": "Concept",
        "color": "#818cf8",
        "months": 3,
        "description": "Initial pitch development, story bible, and prototype planning."
      },
      {
        "id": "prototype",
        "name": "Prototype",
        "color": "#6366f1",
        "months": 4,
        "description": ""
      },
      {
        "id": "vs",
        "name": "VS",
        "color": "#4f46e5",
        "months": 3,
        "description": ""
      }
    ],
    "phaseAssignment": {
      "2025-08": "concept",
      "2025-09": "concept",
      "2025-10": "concept",
      "2025-11": "prototype"
    },
    "computed": {
      "totalAllocated": 36,
      "remaining": 0,
      "ranges": [
        {
          "id": "concept",
          "startMonth": "Aug 25",
          "endMonth": "Oct 25",
          "startIdx": 0,
          "endIdx": 2,
          "liveBudget": 540000
        },
        {
          "id": "prototype",
          "startMonth": "Nov 25",
          "endMonth": "Feb 26",
          "startIdx": 3,
          "endIdx": 6,
          "liveBudget": 920000
        }
      ]
    }
  },
  "greenlit": {
    "phases": [
      {
        "id": "concept",
        "name": "Concept",
        "color": "#818cf8",
        "months": 3,
        "description": ""
      }
    ],
    "phaseAssignment": {
      "2025-08": "concept",
      "2025-09": "concept",
      "2025-10": "concept"
    },
    "computed": {
      "totalAllocated": 36,
      "remaining": 0,
      "ranges": []
    }
  },
  "greenlitLocked": true,
  "updatedAt": "2026-04-22T11:14:00Z"
}
```

#### `PUT /projects/:id/phases/:mode`

Replaces entire phase array for a mode (`live` or `greenlit`).

**Request**
```http
PUT /projects/prj_2k9l/phases/live HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "phases": [
    {
      "id": "concept",
      "name": "Concept",
      "color": "#818cf8",
      "months": 3,
      "description": "Initial pitch and story bible."
    },
    {
      "id": "prototype",
      "name": "Prototype",
      "color": "#6366f1",
      "months": 6,
      "description": "Playable prototype + greybox levels."
    },
    {
      "id": "vs",
      "name": "VS",
      "color": "#4f46e5",
      "months": 3,
      "description": ""
    }
  ]
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "mode": "live",
  "phases": [
    { "id": "concept", "name": "Concept", "color": "#818cf8", "months": 3, "description": "Initial pitch and story bible." },
    { "id": "prototype", "name": "Prototype", "color": "#6366f1", "months": 6, "description": "Playable prototype + greybox levels." },
    { "id": "vs", "name": "VS", "color": "#4f46e5", "months": 3, "description": "" }
  ],
  "phaseAssignment": {
    "2025-08": "concept",
    "2025-09": "concept",
    "2025-10": "concept",
    "2025-11": "prototype",
    "2025-12": "prototype"
  },
  "computed": {
    "totalAllocated": 12,
    "remaining": 24
  },
  "warnings": [
    "24 months unassigned — consider adding more phases or extending existing ones."
  ],
  "updatedAt": "2026-05-01T13:30:00Z",
  "updatedBy": "usr_001",
  "auditEntryId": "aud_p9k2"
}
```

**Notes**
- Server **always** rebuilds `phaseAssignment` from new array. Don't accept it in request.
- `warnings` non-blocking; under-allocation/over-allocation allowed.
- `mode: "greenlit"` requires `editPhases` permission AND `greenlitLocked === false` OR admin override.
- New phases without `id` get one server-side; existing IDs preserved.

#### `POST /projects/:id/phases/:mode/sync`

Copies one mode's phases to the other.

**Request**
```http
POST /projects/prj_2k9l/phases/live/sync HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "from": "greenlit"
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "syncedTo": "live",
  "syncedFrom": "greenlit",
  "phaseCount": 9,
  "auditEntryId": "aud_q1n5"
}
```

#### `PATCH /projects/:id/phases/greenlit/lock`

Toggles greenlit-phases lock.

**Request**
```http
PATCH /projects/prj_2k9l/phases/greenlit/lock HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "locked": false
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "greenlitLocked": false,
  "unlockedAt": "2026-05-01T14:00:00Z",
  "unlockedBy": "usr_001",
  "auditEntryId": "aud_r3p7"
}
```

---


# Budget Management

## Game Budget Grid

The most complex page in the application. The data model has more dimensions, the editing patterns are richer, and the FX cascade applies to almost every read.

### Editable Fields

Editing happens at three levels: **row metadata**, **cell values**, and **per-cell FX rates**.

#### Row Metadata (per row)

Each row sits in a section/subsection that determines which meta fields it has. Two row "shapes":

**For "person/role" subsections** (`employees`, `contractors_dev`, `contractors_fictions`):

| Field | Type | Storage path |
|---|---|---|
| Role / Title | Text | `row.meta.role` |
| Department | Text (free) or dropdown | `row.meta.department` |
| Name | Text | `row.meta.name` |

**For "item/cost" subsections** (`oneoff_dev`, `operating_dev`, `oneoff_fictions`, `porting_items`, `external_items`):

| Field | Type | Storage path |
|---|---|---|
| Item | Text | `row.meta.item` |
| Category | Text (free) or dropdown | `row.meta.category` |
| Detail | Text | `row.meta.detail` |

**Plus, on every row:**

| Field | Type | Storage path |
|---|---|---|
| Section assignment | Dropdown (one of 6 sections) | `row.sectionId` |
| Subsection assignment | Dropdown (one of 8 subsections) | `row.subsectionId` |
| Currency override (multi-currency mode only) | "USD" / alt-currency-code | `project.rowCurrencyOverrides[row.id]` |

#### Cell Values

Grid's cells are 2D: `(rowId, monthKey)`. Each row has two parallel cell maps:

| Field | Type | Storage path | When editable |
|---|---|---|---|
| Live cell | Number (USD or alt-currency native) | `row.live[monthKey]` | Always (when month not closed) |
| Greenlit cell | Number (USD or alt-currency native) | `row.greenlit[monthKey]` | Only during active amendment draft |

**Cell editing patterns:**
- Single-cell click + edit
- Click-drag to multi-select
- Multi-cell paste from Excel (clipboard parser auto-fills rectangular range)
- Bulk row actions: copy across, fill, clear
- Right-click context menu with cut/copy/paste/clear

#### Per-Cell FX Rates (multi-currency only)

| Field | Type | Storage path |
|---|---|---|
| Per-cell FX rate | Number (e.g. 1.08) | `row.rates[monthKey]` |
| Per-column spot rate | Number | `project.spotRates[monthKey]` |
| Global spot rate | Number | `project.globalSpotRate` |

Rates can be edited inline (FX panel), in batch (apply one rate to N rows), or by typing USD amount and back-solving the rate.

#### Project-Level Toolbar Controls

| Field | Type | Storage path |
|---|---|---|
| Budget mode toggle | "live" / "greenlit" | UI state, not persisted per-user |
| Currency view toggle | "usd" / "native" | UI state |
| Multi-currency on/off | Boolean | `project.multiCurrency` (set in Settings) |

#### Month Operations

| Action | Storage effect |
|---|---|
| Close a month | Adds `project.closedMonths[mKey] = {closedAt, closedBy}`. Cells become read-only. |
| Reopen a month | Removes the entry. |

### Calculated Fields

Almost every visible number except leaf cells is calculated.

| Field | Formula |
|---|---|
| **Row total** | `Σ row[mode][m.key]` across all months |
| **Subsection total (per month)** | `Σ rowsInSubsection[mode][m.key]` |
| **Section total (per month)** | `sectionTotal(sId, mode, m.key)` |
| **Group total (per month)** | `groupTotal(gId, mode, m.key)` |
| **Grand total (per month)** | `grandTotal(mode, m.key)` |
| **Year total (per column)** | `yearTotal(mode, year, sectionId?)` |
| **Section/group/grand totals across full timeline** | Sum of per-month totals |
| **USD-converted equivalents** | Native value × `cellRate(row, m.key)` if row is alt-currency |
| **Effective totals (the values rendered)** | `eff*Total` — switches between USD and native depending on `multiCurrency` and `currencyView` |
| **`liveAll` / `greenlitAll`** | Sum of grand totals across all months for that mode |
| **`variance`** | `liveAll − greenlitAll` |
| **Variance per cell** | `live[mKey] − greenlit[mKey]` (drives red/green cell highlighting) |
| **Blended FX rate (per month)** | `Σ(native × rate) / Σ(native)` across alt rows |
| **Phase bar (top of grid)** | Maps each month to `phaseFor(m.key)` and renders colored band |
| **Status bar variance %** | `(variance / greenlitAll) × 100` — drives "Amendment Needed" chip when `> 10%` |

**Critical:** the FX cascade — `cellRate → cellUSD → effGrandTotal` — means one cell's rendered value can be affected by edits at three different levels (cell itself, column spot rate, global rate). This is the single hardest piece of business logic to port to backend correctly.

### FX Cascade Details

`cellRate(row, mKey)` (line 1748):
1. `row.rates[mKey]` (per-cell rate)
2. `project.spotRates[mKey]` (per-column spot rate)
3. `project.globalSpotRate` (global default)
4. `1.0` (fallback)

### Endpoints

#### `GET /projects/:id/grid`

Returns everything the grid needs in one round-trip.

**Request**
```http
GET /projects/prj_2k9l/grid HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Optional query parameters**
- `?mode=live` — return only live values
- `?totals=true` (default) — include computed totals

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "startDate": "2025-08",
  "monthCount": 36,
  "months": [
    { "key": "2025-08", "label": "Aug 25", "year": 2025, "phaseId": "concept" },
    { "key": "2025-09", "label": "Sep 25", "year": 2025, "phaseId": "concept" },
    { "key": "2025-10", "label": "Oct 25", "year": 2025, "phaseId": "concept" }
  ],
  "currency": {
    "multiCurrency": true,
    "altCurrency": "GBP",
    "globalSpotRate": 1.27,
    "spotRates": {
      "2025-08": 1.28,
      "2025-09": 1.275
    }
  },
  "closedMonths": {
    "2025-08": { "closedAt": "2025-09-05T10:00:00Z", "closedBy": "Alex Chen" },
    "2025-09": { "closedAt": "2025-10-04T11:30:00Z", "closedBy": "Alex Chen" }
  },
  "rows": [
    {
      "id": "row_n3kp",
      "sectionId": "devfees",
      "subsectionId": "employees",
      "meta": {
        "role": "Lead Programmer",
        "department": "Engineering",
        "name": "Pat Singh"
      },
      "currencyOverride": null,
      "live": {
        "2025-08": 18000,
        "2025-09": 18000,
        "2025-10": 18500
      },
      "greenlit": {
        "2025-08": 18000,
        "2025-09": 18000,
        "2025-10": 18000
      },
      "rates": {}
    },
    {
      "id": "row_q4mr",
      "sectionId": "devfees",
      "subsectionId": "contractors_dev",
      "meta": {
        "role": "UI Contractor",
        "department": "Design",
        "name": "External Studio Ltd"
      },
      "currencyOverride": "GBP",
      "live": {
        "2025-09": 8000,
        "2025-10": 8000
      },
      "greenlit": {
        "2025-09": 8000,
        "2025-10": 8000
      },
      "rates": {
        "2025-09": 1.275,
        "2025-10": 1.27
      }
    }
  ],
  "totals": {
    "live": {
      "byMonth": {
        "2025-08": 540000,
        "2025-09": 562000,
        "2025-10": 558000
      },
      "byGroup": {
        "devcosts": { "byMonth": { "2025-08": 320000, "2025-09": 332000 }, "total": 6240000 },
        "porting": { "byMonth": { "2025-08": 0, "2025-09": 0 }, "total": 580000 },
        "external": { "byMonth": { "2025-08": 220000, "2025-09": 230000 }, "total": 1395000 }
      },
      "bySection": {
        "devfees": { "total": 5100000 },
        "fictions": { "total": 1140000 }
      },
      "grandTotal": 8215000
    },
    "greenlit": {
      "byMonth": { "2025-08": 540000, "2025-09": 540000 },
      "byGroup": {
        "devcosts": { "total": 6000000 },
        "porting": { "total": 600000 },
        "external": { "total": 1400000 }
      },
      "grandTotal": 8000000
    },
    "variance": 215000,
    "variancePct": 2.69
  },
  "greenlitVersion": 3,
  "greenlitLocked": true,
  "greenlitEditing": false,
  "updatedAt": "2026-04-30T17:42:00Z"
}
```

#### `PATCH /projects/:id/grid/cells`

Bulk cell update — the high-traffic endpoint.

**Request**
```http
PATCH /projects/prj_2k9l/grid/cells HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "mode": "live",
  "edits": [
    { "rowId": "row_n3kp", "monthKey": "2025-11", "value": 18500 },
    { "rowId": "row_n3kp", "monthKey": "2025-12", "value": 18500 },
    { "rowId": "row_n3kp", "monthKey": "2026-01", "value": 19000 },
    { "rowId": "row_q4mr", "monthKey": "2025-11", "value": 8000 }
  ]
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "mode": "live",
  "applied": 4,
  "rejected": [],
  "totals": {
    "live": {
      "grandTotal": 8268500,
      "variance": 268500,
      "variancePct": 3.36
    }
  },
  "auditEntryIds": ["aud_c5h1", "aud_c5h2", "aud_c5h3", "aud_c5h4"],
  "updatedAt": "2026-05-01T15:00:00Z"
}
```

**Response — 207 Multi-Status (partial failure)**
```json
{
  "projectId": "prj_2k9l",
  "mode": "live",
  "applied": 2,
  "rejected": [
    {
      "rowId": "row_n3kp",
      "monthKey": "2025-08",
      "value": 19000,
      "reason": "MONTH_CLOSED",
      "message": "August 2025 is closed. Reopen the month to edit."
    },
    {
      "rowId": "row_q4mr",
      "monthKey": "2025-09",
      "value": 8500,
      "reason": "MONTH_CLOSED",
      "message": "September 2025 is closed."
    }
  ],
  "totals": {
    "live": { "grandTotal": 8243500, "variance": 243500 }
  },
  "updatedAt": "2026-05-01T15:01:00Z"
}
```

**Notes**
- `mode: "live"` requires `editBudget`; `mode: "greenlit"` requires `editBudget` AND active amendment draft AND `greenlitEditing === true`.
- `value: null` clears the cell (different from `0`).
- Closed-month rejections reported per-cell — partial application correct.
- Multi-currency rows: `value` is **native** value. Server applies FX cascade for totals.

#### `POST /projects/:id/grid/rows`

**Request**
```http
POST /projects/prj_2k9l/grid/rows HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "sectionId": "devfees",
  "subsectionId": "employees",
  "meta": {
    "role": "Audio Designer",
    "department": "Audio",
    "name": ""
  }
}
```

**Response — 201 Created**
```json
{
  "id": "row_w8x2",
  "sectionId": "devfees",
  "subsectionId": "employees",
  "meta": { "role": "Audio Designer", "department": "Audio", "name": "" },
  "currencyOverride": null,
  "live": {},
  "greenlit": {},
  "rates": {},
  "createdAt": "2026-05-01T15:30:00Z",
  "createdBy": "usr_001",
  "auditEntryId": "aud_d7m3"
}
```

#### `PATCH /projects/:id/grid/rows/:rowId`

**Request**
```http
PATCH /projects/prj_2k9l/grid/rows/row_w8x2 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "meta": {
    "name": "Devon Lee"
  },
  "currencyOverride": "GBP"
}
```

**Response — 200 OK**
```json
{
  "id": "row_w8x2",
  "sectionId": "devfees",
  "subsectionId": "employees",
  "meta": { "role": "Audio Designer", "department": "Audio", "name": "Devon Lee" },
  "currencyOverride": "GBP",
  "updatedAt": "2026-05-01T15:35:00Z",
  "auditEntryId": "aud_e1k4"
}
```

**Notes**
- Meta is partial-merge.
- Changing `sectionId`/`subsectionId` allowed but logged distinctly in audit.
- `currencyOverride: null` removes override.

#### `DELETE /projects/:id/grid/rows/:rowId`

**Request**
```http
DELETE /projects/prj_2k9l/grid/rows/row_w8x2 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "id": "row_w8x2",
  "deleted": true,
  "snapshotId": "snap_g9p1",
  "auditEntryId": "aud_f2n5"
}
```

**Notes**
- Server auto-creates snapshot before deletion.
- Permission: `deleteRows`.

#### `PATCH /projects/:id/grid/fx`

**Request**
```http
PATCH /projects/prj_2k9l/grid/fx HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "globalSpotRate": null,
  "spotRates": {
    "2025-11": 1.272,
    "2025-12": 1.265
  },
  "cellRates": [
    { "rowId": "row_q4mr", "monthKey": "2025-11", "rate": 1.275 },
    { "rowId": "row_q4mr", "monthKey": "2025-12", "rate": 1.27 }
  ]
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "currency": {
    "globalSpotRate": null,
    "spotRates": {
      "2025-08": 1.28,
      "2025-09": 1.275,
      "2025-11": 1.272,
      "2025-12": 1.265
    }
  },
  "updatedCells": 2,
  "totals": {
    "live": { "grandTotal": 8268500, "variance": 268500 }
  },
  "auditEntryId": "aud_h4j2"
}
```

**Notes**
- `globalSpotRate: null` means "no global rate" — cascade falls back to `1.0`.
- `cellRates: rate: null` removes a per-cell rate.
- FX updates don't change stored cell values — they change rendering when `currencyView === "usd"`.

#### `POST /projects/:id/grid/months/:monthKey/close`

**Request**
```http
POST /projects/prj_2k9l/grid/months/2025-10/close HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "monthKey": "2025-10",
  "closedAt": "2026-05-01T16:00:00Z",
  "closedBy": "usr_001",
  "auditEntryId": "aud_i7l8"
}
```

#### `DELETE /projects/:id/grid/months/:monthKey/close`

**Request**
```http
DELETE /projects/prj_2k9l/grid/months/2025-10/close HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "monthKey": "2025-10",
  "reopenedAt": "2026-05-01T16:30:00Z",
  "reopenedBy": "usr_001",
  "auditEntryId": "aud_j9m0"
}
```

#### `POST /projects/:id/grid/import`

CSV import. Two-step preview/commit pattern.

**Request — preview**
```http
POST /projects/prj_2k9l/grid/import?action=preview HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(CSV file as form data field "file")
```

**Response — 200 OK**
```json
{
  "previewId": "prv_n3p7",
  "fileName": "Q3_budget.csv",
  "detectedMonths": ["2025-08", "2025-09", "2025-10", "2025-11"],
  "rows": [
    {
      "tempId": "tmp_001",
      "sectionId": "devfees",
      "subsectionId": "employees",
      "meta": { "role": "Lead Programmer", "department": "Engineering", "name": "" },
      "live": { "2025-08": 18000, "2025-09": 18000 },
      "confidence": "high"
    },
    {
      "tempId": "tmp_002",
      "sectionId": "external_sec",
      "subsectionId": "external_items",
      "meta": { "item": "Localization", "category": "Loc", "detail": "" },
      "live": { "2025-08": 5000 },
      "confidence": "low",
      "warnings": ["Section assignment uncertain — please confirm."]
    }
  ],
  "expiresAt": "2026-05-01T17:00:00Z"
}
```

**Request — commit**
```http
POST /projects/prj_2k9l/grid/import?action=commit HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "previewId": "prv_n3p7",
  "targetMode": "live",
  "rows": [
    { "tempId": "tmp_001", "sectionId": "devfees", "subsectionId": "employees" },
    { "tempId": "tmp_002", "sectionId": "external_sec", "subsectionId": "external_items" }
  ]
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "imported": 2,
  "skipped": 0,
  "snapshotId": "snap_x4n9",
  "auditEntryId": "aud_k1p2"
}
```

**Notes**
- `previewId` expires after 15-30 min.
- Auto-snapshot before commit.
- Permission: `importCSV`.

### WebSocket / Real-time

```
ws://api.fictions-folio.com/projects/prj_2k9l/grid/subscribe
```

**Server pushes (on any other user's edit)**
```json
{
  "type": "cell_updated",
  "rowId": "row_n3kp",
  "monthKey": "2025-11",
  "mode": "live",
  "value": 18500,
  "updatedBy": "usr_007",
  "updatedAt": "2026-05-01T15:00:00Z"
}
```

### Permissions Summary

| Endpoint | Required permission | Additional gates |
|---|---|---|
| `GET /grid` | studio member, project access | — |
| `PATCH /grid/cells` (live) | `editBudget` | Month must not be closed |
| `PATCH /grid/cells` (greenlit) | `editBudget` | Active amendment draft |
| `POST /grid/rows` | `editBudget` | — |
| `PATCH /grid/rows/:id` | `editBudget` | — |
| `DELETE /grid/rows/:id` | `deleteRows` | — |
| `PATCH /grid/fx` | `editBudget` | `multiCurrency === true` |
| `POST .../months/:key/close` | `editLedger` | All entries reconciled |
| `DELETE .../months/:key/close` | `editLedger` | — |
| `POST /grid/import` | `importCSV` | — |

---


## P&L Projection

The most computation-heavy page in the system. The math drives every greenlight decision and feeds the One Sheet.

### Editable Fields

The page captures inputs across five logical groups: cost structure, partner economics, fees & pricing, developer royalty tiers, and licensor royalty tiers, plus scenario inputs. All values are stored on the project as `glPnl`.

#### Cost Structure

| Field | Type | Default | Storage path |
|---|---|---|---|
| Has Publishing Partner | Boolean toggle | false | `glPnl.hasPubPartner` |
| Publishing Partner Name | Text | "" | `glPnl.pubPartnerName` |
| Development Budget | Integer (USD) | from masterBudget | `glPnl.devBudget` |
| Porting Budget | Integer (USD) | from masterBudget | `glPnl.portingBudget` |
| External Support Budget | Integer (USD) | from masterBudget | `glPnl.externalBudget` |
| Reserve Budget | Integer (USD) | from masterBudget | `glPnl.reserveBudget` |
| Contingency Budget | Integer (USD) | from masterBudget | `glPnl.contingencyBudget` |
| Marketing Budget | Integer (USD) | from masterBudget | `glPnl.marketingBudget` |
| Upfront Engine Fee | Integer (USD) | 0 | `glPnl.upfrontEngineFee` |
| Publishing Fee Rate | Percentage (0–1) | 0.10 | `glPnl.publishingFeeRate` |

#### Partner Contributions (only when `hasPubPartner = true`)

| Field | Type | Default | Storage path |
|---|---|---|---|
| Partner contribution per cost line | Integer (USD) | 0 | `glPnl.pubContrib.{devBudget, portingBudget, externalBudget, reserveBudget, contingencyBudget, marketingBudget}` |

#### Fees & Pricing

| Field | Type | Default | Storage path |
|---|---|---|---|
| Platform Fee | Percentage (0–1) | 0.30 | `glPnl.platformFee` |
| Engine Fee | Percentage (0–1) | 0.05 | `glPnl.engineFee` |
| Retail Price (SRP) | Number | 59.99 | `glPnl.retailPrice` |
| Average Discount Rate | Percentage (0–1) | 0.20 | `glPnl.discountRate` |

#### Developer Royalty Tiers (`glPnl.tiers[]`)

Each tier:

| Field | Type | Notes |
|---|---|---|
| Threshold Type | Enum: `start`, `multi`, `fixed`, `gnr`, `onwards` | `start` = first tier from $0; `multi` = recoupment multiplier; `fixed` = hard dollar threshold; `gnr` = Gross Net Revenue threshold; `onwards` = "all remaining revenue" |
| Threshold Value | Number | Multiplier or dollar amount |
| Developer Share | Percentage (0–1) | Dev's slice of revenue in this tier |
| Publisher Share | Percentage (0–1) | Pub's slice; should sum to 1.0 with dev share |

#### Licensor Royalty Tiers (`glPnl.licensorTiers[]`, when `licensorRoyaltyEnabled`)

Each tier:

| Field | Type | Notes |
|---|---|---|
| Threshold Type | Enum: `start`, `multi`, `fixed`, `gnr`, `mg` | `mg` = Minimum Guarantee |
| Threshold Value | Number | Same logic as dev tiers |
| Licensor Share | Percentage (0–1) | Licensor's cut of after-platform revenue |

Plus:

| Field | Type | Default | Storage path |
|---|---|---|---|
| Licensor Royalty Enabled | Boolean | false | `glPnl.licensorRoyaltyEnabled` |
| Licensor Royalty Rate (legacy single-rate) | Percentage (0–1) | 0.10 | `glPnl.licensorRoyaltyRate` |

#### Scenario Inputs

| Field | Type | Default | Storage path |
|---|---|---|---|
| Scenario unit counts | Array of integers | `[100000, 250000, 500000, 1000000, 2500000]` | `glPnl.scenarioUnits` |
| ROI targets | Array of decimals | `[0, 0.30, 0.50, 1.0]` | `glPnl.roiTargets` |

#### Page-Level Actions

- **Sync from Contracted Budget** button — overwrites the six budget fields with `masterBudget` values.
- **Export** button — opens the export overlay (HTML/PDF print).

### Calculated Fields

#### Cost Aggregations

| Field | Formula |
|---|---|
| `pubFeeBase` | `devBudget + portingBudget + externalBudget + reserveBudget + contingencyBudget` (note: marketing and upfront engine fee are excluded) |
| `publishingFee` | `pubFeeBase × publishingFeeRate` |
| `totalCosts` (a.k.a. `recoupment`) | `pubFeeBase + marketingBudget + upfrontEngineFee + publishingFee` |
| `totalPartnerContrib` | `Σ pubContrib[k]` if partner enabled, else 0 |
| `fictionsRecoupment` | `totalCosts − totalPartnerContrib` |
| Per-line partner percentage | `pubContrib[k] / (devBudget + …) × 100` |

#### Per-Unit Revenue Waterfall

| Field | Formula |
|---|---|
| `avgPrice` | `retailPrice × (1 − discountRate)` |
| `afterPlatformPerUnit` | `avgPrice × (1 − platformFee − engineFee)` |
| `licensorFirstRate` | First tier's `licensorShare` if enabled, else 0 |
| `licensorRoyaltyPerUnit` | `afterPlatformPerUnit × licensorFirstRate` |
| `netPerUnit` | `afterPlatformPerUnit − licensorRoyaltyPerUnit` |

#### Tiered Royalty Waterfalls (`calcPnl(units)` function)

For any unit count, the function computes:

| Field | Formula |
|---|---|
| `grossRev` | `units × avgPrice` |
| `afterPlatform` | `grossRev × (1 − platformFee − engineFee)` |
| **Licensor royalty** | Walk `licensorTiers[]`. Tier slice = `min(afterPlatform, ceiling) − cumulativeAfterPlatform`; royalty = `tierSlice × tier.licensorShare` |
| `netRev` | `afterPlatform − licensorRoyalty` |
| **Dev royalty + Pub royalty** | Walk `tiers[]` against `netRev`. Tier slice × shares |
| `totalExpenses` | `recoupment + devRoyalties + pubRoyalties + licensorRoyalty` |
| `profit` | `netRev − fictionsRecoupment − devRoyalties − pubRoyalties` |
| `cashOnCash` | `netRev / fictionsRecoupment` if recoupment > 0, else 0 |

**Tier ceiling rules** (lines 7480, 7492):

| `thType` | Ceiling formula |
|---|---|
| `start` | 0 (always the first tier) |
| `multi` | `recoupment × thValue` (e.g. multi 1.5 = 150% of total costs) |
| `fixed` | `thValue` (literal dollar threshold) |
| `gnr` | `thValue` (same as fixed, semantically labeled differently) |
| `mg` (licensor only) | `thValue / licensorShare` |
| `onwards` | Infinity |

#### Break-Even & Targets

| Field | Formula |
|---|---|
| `fictionsBE` | `ceil(fictionsRecoupment / netPerUnit)` |
| `partnerBE` | Binary search (80 iterations): find units where cumulative publisher tier royalties equal `partnerContrib` |
| `findUnitsForROI(target)` | Binary search (80 iterations): find units where `profit / fictionsRecoupment = target` |
| `roiResults[]` | Map each `roiTargets[]` value through `findUnitsForROI`, then through `calcPnl` |
| `scenarios[]` | Map each `scenarioUnits[]` value through `calcPnl` |

#### Sync Indicator

| Field | Formula |
|---|---|
| `hasDiff` (yellow "Sync from Contracted Budget" indicator) | True if any of the six budget fields differs from its `masterBudget` analog |
| `hasData` | True if `Σ masterBudget > 0` |

### Endpoints

#### `GET /projects/:id/pnl`

**Request**
```http
GET /projects/prj_2k9l/pnl HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "inputs": {
    "hasPubPartner": true,
    "pubPartnerName": "Stratosphere Games",
    "devBudget": 6500000,
    "portingBudget": 600000,
    "externalBudget": 1400000,
    "reserveBudget": 250000,
    "contingencyBudget": 1000000,
    "marketingBudget": 600000,
    "upfrontEngineFee": 200000,
    "publishingFeeRate": 0.10,
    "pubContrib": {
      "devBudget": 2000000,
      "portingBudget": 0,
      "externalBudget": 500000,
      "reserveBudget": 0,
      "contingencyBudget": 0,
      "marketingBudget": 600000
    },
    "platformFee": 0.30,
    "engineFee": 0.05,
    "retailPrice": 59.99,
    "discountRate": 0.20,
    "tiers": [
      { "thType": "start", "thValue": 0,    "devShare": 0.50, "pubShare": 0.50 },
      { "thType": "multi", "thValue": 1.0,  "devShare": 0.60, "pubShare": 0.40 },
      { "thType": "multi", "thValue": 2.0,  "devShare": 0.70, "pubShare": 0.30 },
      { "thType": "onwards", "thValue": 0,  "devShare": 0.80, "pubShare": 0.20 }
    ],
    "licensorRoyaltyEnabled": true,
    "licensorRoyaltyRate": 0.10,
    "licensorTiers": [
      { "thType": "start",   "thValue": 0,        "licensorShare": 0.10 },
      { "thType": "mg",      "thValue": 500000,   "licensorShare": 0.10 },
      { "thType": "onwards", "thValue": 0,        "licensorShare": 0.15 }
    ],
    "scenarioUnits": [100000, 250000, 500000, 1000000, 2500000],
    "roiTargets": [0, 0.30, 0.50, 1.0]
  },
  "computed": {
    "costs": {
      "pubFeeBase": 9750000,
      "publishingFee": 975000,
      "totalCosts": 11525000,
      "totalPartnerContrib": 3100000,
      "fictionsRecoupment": 8425000,
      "fictionsRecoupmentPct": 26.90,
      "partnerRecoupmentPct": 73.10
    },
    "perUnit": {
      "avgPrice": 47.99,
      "platformFeeAmount": 14.40,
      "engineFeeAmount": 2.40,
      "afterPlatformPerUnit": 31.19,
      "licensorRoyaltyPerUnit": 3.12,
      "netPerUnit": 28.07
    },
    "breakEven": {
      "fictionsBE": 300214,
      "partnerBE": 850000
    },
    "scenarios": [
      {
        "units": 100000,
        "grossRev": 4799000,
        "afterPlatform": 3119350,
        "licensorRoyalty": 311935,
        "netRev": 2807415,
        "devRoyalties": 1403707,
        "pubRoyalties": 1403707,
        "totalExpenses": 13243349,
        "profit": -8425000,
        "cashOnCash": 0.33
      },
      {
        "units": 1000000,
        "grossRev": 47990000,
        "afterPlatform": 31193500,
        "licensorRoyalty": 4078025,
        "netRev": 27115475,
        "devRoyalties": 14860284,
        "pubRoyalties": 6258491,
        "totalExpenses": 35721800,
        "profit": -2428300,
        "cashOnCash": 3.22
      }
    ],
    "roiResults": [
      { "roi": 0,    "units": 300214,  "profit": 0 },
      { "roi": 0.30, "units": 425000,  "profit": 2527500 },
      { "roi": 0.50, "units": 510000,  "profit": 4212500 },
      { "roi": 1.0,  "units": 720000,  "profit": 8425000 }
    ]
  },
  "sync": {
    "hasContractedData": true,
    "diff": {
      "developmentCosts": { "contracted": 6000000, "pnl": 6500000, "diff": 500000 },
      "marketing":        { "contracted": 500000,  "pnl": 600000,  "diff": 100000 }
    },
    "needsSync": true
  },
  "greenlitVersion": 3,
  "updatedAt": "2026-04-22T11:14:00Z"
}
```

#### `PATCH /projects/:id/pnl`

Partial update of any input field. Server recomputes all derived values.

**Request — update pricing**
```http
PATCH /projects/prj_2k9l/pnl HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "retailPrice": 69.99,
  "discountRate": 0.25
}
```

**Request — update tiers (full replacement)**
```http
PATCH /projects/prj_2k9l/pnl HTTP/1.1
Content-Type: application/json

{
  "tiers": [
    { "thType": "start", "thValue": 0,   "devShare": 0.50, "pubShare": 0.50 },
    { "thType": "multi", "thValue": 1.5, "devShare": 0.65, "pubShare": 0.35 },
    { "thType": "onwards", "thValue": 0, "devShare": 0.75, "pubShare": 0.25 }
  ]
}
```

**Request — update partner contribution**
```http
PATCH /projects/prj_2k9l/pnl HTTP/1.1
Content-Type: application/json

{
  "pubContrib": {
    "devBudget": 2500000,
    "marketingBudget": 700000
  }
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "inputs": {
    "retailPrice": 69.99,
    "discountRate": 0.25
  },
  "computed": {
    "perUnit": {
      "avgPrice": 52.49,
      "afterPlatformPerUnit": 34.12,
      "netPerUnit": 30.71
    },
    "breakEven": {
      "fictionsBE": 274369,
      "partnerBE": 780000
    }
  },
  "updatedAt": "2026-05-01T16:00:00Z",
  "auditEntryId": "aud_p2k7"
}
```

**Notes**
- Tier arrays are full-replacement.
- `pubContrib` is partial-merge.
- Server-side validation rules:
  - `platformFee + engineFee ≤ 1.0`
  - `discountRate < 1.0`
  - For each tier: `devShare + pubShare = 1.0` (within ±0.01)
  - For licensor tiers: `licensorShare ≤ 1.0`
  - First tier must be `thType: "start"` with `thValue: 0`
  - Last tier must be `thType: "onwards"`

**Validation error response (422):**
```json
{
  "error": "VALIDATION_FAILED",
  "details": [
    { "field": "tiers[1].devShare + tiers[1].pubShare", "message": "Must sum to 1.0; got 0.95" },
    { "field": "tiers", "message": "Last tier must have thType 'onwards'" }
  ]
}
```

#### `POST /projects/:id/pnl/sync-from-contracted`

One-click action: copy `masterBudget` values into corresponding P&L cost fields.

**Request**
```http
POST /projects/prj_2k9l/pnl/sync-from-contracted HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "synced": {
    "developmentCosts": { "from": 6000000, "to": 6500000 },
    "marketing":        { "from": 600000,  "to": 500000 }
  },
  "computed": {
    "costs": {
      "totalCosts": 11525000,
      "fictionsRecoupment": 8425000
    }
  },
  "updatedAt": "2026-05-01T16:15:00Z",
  "auditEntryId": "aud_q4n8"
}
```

#### `POST /projects/:id/pnl/calculate`

Stateless "what-if" endpoint — runs `calcPnl(units)` for arbitrary unit counts without persisting.

**Request**
```http
POST /projects/prj_2k9l/pnl/calculate HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "units": [50000, 175000, 400000],
  "roiTargets": [0.40]
}
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "scenarios": [
    {
      "units": 50000,
      "grossRev": 2399500,
      "netRev": 1403707,
      "devRoyalties": 701853,
      "pubRoyalties": 701853,
      "profit": -8425000,
      "cashOnCash": 0.17
    },
    {
      "units": 175000,
      "grossRev": 8398250,
      "netRev": 4912974,
      "devRoyalties": 2456487,
      "pubRoyalties": 2456487,
      "profit": -8425000,
      "cashOnCash": 0.58
    }
  ],
  "roiResults": [
    { "roi": 0.40, "units": 463000, "profit": 3370000 }
  ]
}
```

**Notes**
- Stateless and does not write or audit. Safe to call repeatedly.

### Permissions Summary (P&L)

| Endpoint | Required permission | Additional gates |
|---|---|---|
| `GET /pnl` | studio member, project access | — |
| `PATCH /pnl` | `editSettings` | If greenlit is locked, must be in active amendment draft |
| `POST /pnl/sync-from-contracted` | `editSettings` | — |
| `POST /pnl/calculate` | studio member, project access | — |

---

## Amendments Workflow

This page is less about input fields and more about **state transitions**. The amendment is a multi-stage record that moves through `draft → submitted → approved | rejected | deleted`.

### Amendment Lifecycle

```
        ┌──────────────────────────────────────────────┐
        │                                              │
   [START]                                             │
        │                                              ▼
        ▼                                       ┌───────────┐
  ┌─────────┐  Submit ┌───────────┐ Approve ┌──►│  APPROVED │ ← bumps GL version
  │  DRAFT  │────────►│ SUBMITTED │─────────┘   └───────────┘
  └─────────┘         └───────────┘
        │                   │
   Discard            Reject │
        │                   │
        ▼                   ▼
   [GONE]             ┌───────────┐
                      │  REJECTED │
                      └───────────┘
                            │
                       Delete
                            ▼
                       [GONE]
```

Plus a parallel queue: **Budget Change Reviews** — smaller cell-level edits from Reconciliation auto-adjustments or Developer Portal.

### Editable Fields

#### Amendment Draft (when `amendmentDraft !== null`)

| Field | Type | Default | Storage path |
|---|---|---|---|
| Reason | Multiline text | "" | `amendmentDraft.reason` (required) |
| Term Changes notes | Multiline text | "" | `amendmentDraft.termChanges.notes` |
| Checklist: Update Contracted Budget | Boolean | false | `amendmentDraft.checklist.contractedBudget` |
| Checklist: Export new P&L | Boolean | false | `amendmentDraft.checklist.exportPnl` |
| Checklist: Export new One Sheet | Boolean | false | `amendmentDraft.checklist.exportOneSheet` |

The proposed budget changes themselves are not edited on this page — they live in the **greenlit budget grid** during the draft (when `greenlitEditing === true`).

#### Submit / Reject / Approve

| Action | Body field | Permission |
|---|---|---|
| Submit draft | `reason` (already in draft) | `editSettings`, draft owner |
| Approve | optional `approvalNote` | `approveAmendments` |
| Reject | optional `rejectionReason` | `approveAmendments` |
| Delete | optional `deletionReason` | `editSettings` (owner) or admin |

#### Budget Change Review Actions

| Action | Body field | Permission |
|---|---|---|
| Approve a batch | optional `note` | `approveBudgetChanges` |
| Reject a batch | required `reason` | `approveBudgetChanges` |

### Calculated Fields

#### Status Bar (top of page)

| Field | Formula |
|---|---|
| `liveTot` | `Σ grandTotal("live", m.key)` over `msLive` |
| `glTot` | `Σ grandTotal("greenlit", m.key)` over `msGreenlit` |
| `variance` | `liveTot − glTot` |
| `varPct` | `(variance / glTot) × 100` |
| Pending Finance Approval count | `amendments.filter(status === "submitted").length` |
| Pending Budget Changes count | `changeLog.filter(status === "pending").length` |

#### Amendment History Table

| Field | Source |
|---|---|
| Columns | "Initial Deal" + one column per approved amendment + "Current Live" |
| Initial Deal column | First approved amendment's `groupDeltas[].greenlit` |
| Amendment N column | That amendment's `groupDeltas[].proposed` |
| Current Live column | `Σ groupTotal(g.id, "live", m.key)` |
| Per-row Total Change | `lastColumn − firstColumn` |
| Cell highlight | Red if increased, green if decreased |

#### Per-Amendment Card

| Field | Formula |
|---|---|
| `currentGLTotal` | Snapshot at submission time of `glTot` |
| `proposedTotal` | Sum of `groupDeltas[].proposed` |
| `delta` | `proposedTotal − currentGLTotal` |
| Group deltas (per group) | `{name, color, greenlit (before), proposed (after), delta}` |
| `pnlCompleted` | All three checklist items true |

#### Submit Button Gate

| Condition | Required |
|---|---|
| `amendmentDraft.checklist.contractedBudget` | true |
| `amendmentDraft.checklist.exportPnl` | true |
| `amendmentDraft.checklist.exportOneSheet` | true |
| `amendmentDraft.reason.trim()` | non-empty |

#### "Amendment Needed" Indicator

| Condition | Where shown |
|---|---|
| `\|varPct\| > 10 && glLocked && !isDev && perms.editSettings` | Yellow chip in project status bar |

### Endpoints

#### `GET /projects/:id/amendments`

**Request**
```http
GET /projects/prj_2k9l/amendments HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "currentGreenlit": {
    "version": 3,
    "lockedAt": "2026-02-14T15:00:00Z",
    "totalGreenlit": 9750000,
    "totalLive": 10215000,
    "variance": 465000,
    "variancePct": 4.77,
    "amendmentNeeded": false
  },
  "draft": null,
  "amendments": [
    {
      "id": "amd_a1b2",
      "status": "approved",
      "currentGLVersion": 1,
      "newGLVersion": 2,
      "requestedBy": "Alex Chen",
      "requestedAt": "2025-12-10T14:00:00Z",
      "submittedAt": "2025-12-10T14:30:00Z",
      "approvedBy": "Sam Park",
      "approvedAt": "2025-12-12T09:15:00Z",
      "reason": "Additional QA cycle required after publisher feedback on Alpha milestone.",
      "termChanges": { "notes": "Extended QA window by 2 months." },
      "currentGLTotal": 9000000,
      "proposedTotal": 9450000,
      "delta": 450000,
      "groupDeltas": [
        { "id": "devcosts", "name": "Development Costs", "color": "#6366f1", "greenlit": 6000000, "proposed": 6200000, "delta": 200000 },
        { "id": "porting",  "name": "Porting Costs",     "color": "#f59e0b", "greenlit": 600000,  "proposed": 600000,  "delta": 0 },
        { "id": "external", "name": "External Support",  "color": "#10b981", "greenlit": 1400000, "proposed": 1650000, "delta": 250000 }
      ],
      "checklist": {
        "contractedBudget": true,
        "exportPnl": true,
        "exportOneSheet": true
      },
      "pnlCompleted": true,
      "snapshotId": "snap_p3k1"
    }
  ],
  "history": {
    "columns": [
      { "label": "Initial Deal", "color": "#64748b", "values": { "Development Costs": 6000000, "Porting Costs": 600000, "External Support": 1400000 }, "total": 8000000 },
      { "label": "Amendment 1", "color": "#6366f1", "date": "Dec 10, 2025", "values": { "Development Costs": 6200000, "Porting Costs": 600000, "External Support": 1650000 }, "total": 8450000 },
      { "label": "Current Live", "color": "#10b981", "values": { "Development Costs": 6240000, "Porting Costs": 580000, "External Support": 1395000 }, "total": 8215000 }
    ]
  },
  "budgetChangeQueue": [
    {
      "id": "bch_x7p2",
      "submittedBy": "Jamie Rivera",
      "submittedAt": "2026-04-28T13:45:00Z",
      "source": "dev-portal",
      "status": "pending",
      "note": "Need to bring on a contract animator for 3 months to hit Alpha.",
      "changes": [
        { "rowId": "row_n3kp", "rowName": "Animation Contractor", "monthKey": "2026-05", "oldValue": 0, "newValue": 12000 },
        { "rowId": "row_n3kp", "rowName": "Animation Contractor", "monthKey": "2026-06", "oldValue": 0, "newValue": 12000 },
        { "rowId": "row_n3kp", "rowName": "Animation Contractor", "monthKey": "2026-07", "oldValue": 0, "newValue": 12000 }
      ]
    }
  ]
}
```

#### `POST /projects/:id/amendments/draft`

Open a new amendment draft. Only one draft at a time per project.

**Request**
```http
POST /projects/prj_2k9l/amendments/draft HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "reason": "Initial draft note (optional, can be edited later)"
}
```

**Response — 201 Created**
```json
{
  "draft": {
    "id": "amd_draft_w4k2",
    "status": "draft",
    "currentGLVersion": 3,
    "openedBy": "Alex Chen",
    "openedAt": "2026-05-01T17:00:00Z",
    "reason": "Initial draft note (optional, can be edited later)",
    "termChanges": { "notes": "" },
    "checklist": {
      "contractedBudget": false,
      "exportPnl": false,
      "exportOneSheet": false
    },
    "currentGLTotal": 9750000,
    "proposedTotal": 9750000,
    "delta": 0,
    "groupDeltas": [
      { "id": "devcosts", "name": "Development Costs", "greenlit": 6200000, "proposed": 6200000, "delta": 0 },
      { "id": "porting",  "name": "Porting Costs",     "greenlit": 600000,  "proposed": 600000,  "delta": 0 },
      { "id": "external", "name": "External Support",  "greenlit": 1650000, "proposed": 1650000, "delta": 0 }
    ]
  },
  "greenlitEditing": true,
  "auditEntryId": "aud_r8s2"
}
```

**Side effects**
- Sets `project.greenlitEditing = true` — unlocks greenlit grid for editing.
- Sets `project.greenlitLocked = false` for duration of draft.
- Auto-creates snapshot before opening (rollback point).

**Error responses**
- `409 Conflict` — draft already exists.

#### `PATCH /projects/:id/amendments/draft`

**Request**
```http
PATCH /projects/prj_2k9l/amendments/draft HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "reason": "External Support contractor rates increased due to delayed scope. Adding 3 months of QA buffer.",
  "termChanges": {
    "notes": "QA window extended; no royalty term changes."
  },
  "checklist": {
    "contractedBudget": true,
    "exportPnl": true
  }
}
```

**Response — 200 OK**
```json
{
  "draft": {
    "id": "amd_draft_w4k2",
    "reason": "External Support contractor rates increased due to delayed scope. Adding 3 months of QA buffer.",
    "termChanges": { "notes": "QA window extended; no royalty term changes." },
    "checklist": {
      "contractedBudget": true,
      "exportPnl": true,
      "exportOneSheet": false
    },
    "submitReady": false,
    "submitBlockers": ["checklist.exportOneSheet must be true"]
  },
  "proposedTotal": 10100000,
  "delta": 350000,
  "auditEntryId": "aud_t1u4"
}
```

**Notes**
- `proposedTotal` and `delta` reflect **current state of greenlit grid** — update automatically as user edits cells.
- `submitReady` is server's view of whether Submit would succeed.

#### `DELETE /projects/:id/amendments/draft`

**Request**
```http
DELETE /projects/prj_2k9l/amendments/draft HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "discardedDraftId": "amd_draft_w4k2",
  "greenlitRestored": true,
  "snapshotRestored": "snap_v5w6",
  "auditEntryId": "aud_u3v7"
}
```

**Side effects**
- Restores greenlit grid from pre-draft snapshot — any edits made during draft are reverted.
- Sets `project.greenlitEditing = false`, `project.greenlitLocked = true`.

#### `POST /projects/:id/amendments/draft/submit`

**Request**
```http
POST /projects/prj_2k9l/amendments/draft/submit HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "amendment": {
    "id": "amd_e7f8",
    "status": "submitted",
    "currentGLVersion": 3,
    "requestedBy": "Alex Chen",
    "requestedAt": "2026-05-01T17:00:00Z",
    "submittedAt": "2026-05-01T17:30:00Z",
    "reason": "External Support contractor rates increased…",
    "currentGLTotal": 9750000,
    "proposedTotal": 10100000,
    "delta": 350000,
    "groupDeltas": [
      { "id": "devcosts", "greenlit": 6200000, "proposed": 6200000, "delta": 0 },
      { "id": "porting",  "greenlit": 600000,  "proposed": 600000,  "delta": 0 },
      { "id": "external", "greenlit": 1650000, "proposed": 2000000, "delta": 350000 }
    ],
    "snapshotId": "snap_w8x9"
  },
  "auditEntryId": "aud_v5w8"
}
```

**Side effects**
- Captures `groupDeltas` from current greenlit grid state.
- Sets `project.greenlitEditing = false` (grid re-locks until approval).
- Sets `project.greenlitLocked = true`.
- Notifies users with `approveAmendments` permission.

**Error responses**
- `422` — checklist incomplete or reason empty
- `409` — no active draft

#### `POST /projects/:id/amendments/:amendmentId/approve`

**Request**
```http
POST /projects/prj_2k9l/amendments/amd_e7f8/approve HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "approvalNote": "Approved with caveats — please flag if external costs exceed 2.1M."
}
```

**Response — 200 OK**
```json
{
  "amendment": {
    "id": "amd_e7f8",
    "status": "approved",
    "currentGLVersion": 3,
    "newGLVersion": 4,
    "approvedBy": "Sam Park",
    "approvedAt": "2026-05-02T09:00:00Z",
    "approvalNote": "Approved with caveats — please flag if external costs exceed 2.1M.",
    "snapshotId": "snap_w8x9"
  },
  "project": {
    "greenlitVersion": 4,
    "greenlitDate": "2026-05-02",
    "greenlitLocked": true,
    "totalGreenlit": 10100000
  },
  "auditEntryId": "aud_x1y2"
}
```

**Side effects**
- `greenlitVersion` bumped (3 → 4).
- `greenlitDate` updated.
- New row in `greenlitHistory[]` capturing previous version's snapshot.
- Notification consumers fired.

#### `POST /projects/:id/amendments/:amendmentId/reject`

**Request**
```http
POST /projects/prj_2k9l/amendments/amd_e7f8/reject HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "rejectionReason": "External cost increase needs publisher sign-off first. Please attach the publisher email and resubmit."
}
```

**Response — 200 OK**
```json
{
  "amendment": {
    "id": "amd_e7f8",
    "status": "rejected",
    "rejectedBy": "Sam Park",
    "rejectedAt": "2026-05-02T09:30:00Z",
    "rejectionReason": "External cost increase needs publisher sign-off first."
  },
  "auditEntryId": "aud_y3z4"
}
```

**Side effects**
- `greenlitVersion` not bumped.
- Greenlit grid not modified.
- Producer notified to revise and resubmit.

#### `DELETE /projects/:id/amendments/:amendmentId`

For approved amendments, **reverts** the greenlight version.

**Request**
```http
DELETE /projects/prj_2k9l/amendments/amd_e7f8 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "deletionReason": "Approved in error — wrong project."
}
```

**Response — 200 OK**
```json
{
  "deletedAmendmentId": "amd_e7f8",
  "deletedAt": "2026-05-02T10:00:00Z",
  "deletedBy": "Alex Chen",
  "previousStatus": "approved",
  "greenlitVersionReverted": true,
  "currentGreenlitVersion": 3,
  "auditEntryId": "aud_z5a6"
}
```

**Notes**
- For approved amendments, requires admin or `manageUsers` permission.
- Server walks `greenlitHistory[]` and restores prior version's snapshot.

#### `POST /projects/:id/budget-changes/:batchId/approve`

**Request**
```http
POST /projects/prj_2k9l/budget-changes/bch_x7p2/approve HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "note": "Approved — animator hired."
}
```

**Response — 200 OK**
```json
{
  "batchId": "bch_x7p2",
  "status": "approved",
  "appliedChanges": 3,
  "reviewedBy": "Alex Chen",
  "reviewedAt": "2026-05-02T11:00:00Z",
  "note": "Approved — animator hired.",
  "totals": {
    "live": { "grandTotal": 10251000, "variance": 501000 }
  },
  "auditEntryId": "aud_b7c8"
}
```

#### `POST /projects/:id/budget-changes/:batchId/reject`

**Request**
```http
POST /projects/prj_2k9l/budget-changes/bch_x7p2/reject HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "reason": "Need formal scope change request first — please open an amendment."
}
```

**Response — 200 OK**
```json
{
  "batchId": "bch_x7p2",
  "status": "rejected",
  "reviewedBy": "Alex Chen",
  "reviewedAt": "2026-05-02T11:15:00Z",
  "reason": "Need formal scope change request first — please open an amendment.",
  "auditEntryId": "aud_d9e0"
}
```

### Permissions Summary (Amendments)

| Endpoint | Required permission | Additional gates |
|---|---|---|
| `GET /amendments` | studio member, project access | — |
| `POST /amendments/draft` | `editSettings` | No existing draft; greenlit must be locked |
| `PATCH /amendments/draft` | `editSettings`, draft owner | Draft must exist |
| `DELETE /amendments/draft` | `editSettings`, draft owner | Draft must exist |
| `POST .../draft/submit` | `editSettings`, draft owner | Checklist complete, reason non-empty |
| `POST .../:id/approve` | `approveAmendments` | Amendment must be `submitted` |
| `POST .../:id/reject` | `approveAmendments` | Amendment must be `submitted` |
| `DELETE .../:id` | `editSettings` (owner) for non-approved; `manageUsers` for approved | — |
| `POST /budget-changes/:id/approve` | `approveBudgetChanges` | Batch must be `pending` |
| `POST /budget-changes/:id/reject` | `approveBudgetChanges` | Batch must be `pending` |

### Notification Hooks

| Event | Recipients |
|---|---|
| `amendment.submitted` | Users with `approveAmendments` |
| `amendment.approved` | Amendment requester + all project members |
| `amendment.rejected` | Amendment requester |
| `budget_change.submitted` | Users with `approveBudgetChanges` |
| `budget_change.approved` | Submitter |
| `budget_change.rejected` | Submitter |

### Data Integrity Notes

1. **Only one draft amendment per project at a time** — partial unique index: `UNIQUE WHERE status = 'draft'`.
2. **Atomic greenlit version bump** — when approving: bump version, snapshot prior, write new greenlit values. All in one transaction.
3. **Group deltas captured at submit time, not approve time.**
4. **Tier validation on every P&L PATCH** — use ±0.01 tolerance or store shares as integer basis points.
5. **Audit every state transition.**
6. **Approval auto-syncs P&L** — when an amendment is approved, `glPnl` cost fields should be updated.

---


# Operational Financial Workflow

## Game Ledger / Marketing Ledger

These are the same UI/code path with one boolean flag (`isMarketingLedger`) that filters which entries are shown. Highest-frequency editing surface in the entire app.

### Editable Fields

Each ledger entry (`project.ledger[]`) has the following editable fields:

| Field | Type | Storage path | Notes |
|---|---|---|---|
| Invoice Number | Text | `entry.invoice` | Free-text, e.g. "INV-2026-0142" |
| Payee / Vendor | Text | `entry.payee` (with fallback to `entry.vendor`) | Required |
| Original Amount | Number | `entry.originalAmount` | Amount as it appears on the invoice |
| Original Currency | Dropdown | `entry.originalCurrency` | Supported codes: USD, EUR, GBP, JPY, CAD, AUD, CHF, CNY, KRW, BRL, MXN, SEK, NOK, DKK, PLN, CZK, INR, SGD, HKD, NZD, ZAR |
| Total Billed (USD) | Number | `entry.totalBilled` | If USD, equals `originalAmount`. If non-USD, manually entered or computed via FX. |
| Status | Dropdown | `entry.status` | Enum: `Draft`, `Sent to Finance`, `Paid`, `Disputed` |
| Date | Date | `entry.date` | Generic date field |
| Invoice Date | Date | `entry.invoiceDate` | The date on the invoice; drives reconciliation month bucketing |
| Category | Picker | `entry.category` | Hierarchical: top-level group → optional sub-category. From `LEDGER_CATEGORIES` (line 320). |
| Description / Memo | Text | `entry.description` or `entry.memo` | Free-text |
| Attachment | File | `entry.attachment = {name, data, type, size}` | Optional PDF/image |

#### Page-Level Actions

| Action | Effect |
|---|---|
| Add Row | Creates empty entry; pre-fills `category` from current sub-tab |
| Import QB Export | CSV/XLSX upload; runs through fingerprinting; imported entries enter the `reconItems` queue |
| Scan Invoice | File upload; calls Anthropic API; parses returned JSON into draft entry |
| Send to Finance | Per-row action; downloads attachment, copies email to clipboard, sets status |
| Delete Row | Removes the entry |
| Right-click context menu | Cut/copy/paste/duplicate |
| Sub-tab navigation | Filters by category group |
| Export | Opens export overlay (CSV / HTML for printing) |

#### Allocations (link to budget grid)

Allocations are part of a ledger entry but **not edited on this page** — managed on Reconciliation. Each entry has:

```json
"allocations": [
  { "id": "alloc_a1b2", "rowId": "row_n3kp", "monthKey": "2026-04", "amount": 12000 },
  { "id": "alloc_c3d4", "rowId": "row_q4mr", "monthKey": "2026-04", "amount": 8000 }
]
```

### Calculated Fields

| Field | Formula |
|---|---|
| **Reconciliation status icon** | `allocated >= total - 0.01` → ✓ (green); `0 < allocated < total` → ◯ (yellow); `allocated == 0` → blank |
| **`allocated` per entry** | `Σ entry.allocations[].amount` |
| **`isUSD`** | `(entry.originalCurrency \|\| "USD") === "USD"` |
| **Total Billed (when USD)** | Mirrors `originalAmount` (read-only display) |
| **Filtered entries** | Based on ledger type and sub-tab |
| **`totalBilledSum`** (header KPI) | `Σ filteredEntries.totalBilled` |
| **Group subtotals** (in expandable group headers) | `Σ groupEntries.totalBilled` |
| **Sort order** | `[...ledger].sort()` by `ledgerSort.col` |
| **Pending reconciliation count** | `unallocated.length` |
| **Per-entry "remaining" amount** | `totalBilled − allocated` |

### Categories Structure

`LEDGER_CATEGORIES` (line 320) is the master taxonomy:

```
Development Costs → Salaries → Engineering, Design, Art, Audio, Production, QA
                  → Contractors → (same departments)
                  → Operating → Software, Infrastructure, Office, ...
External Support  → QA, Localization, Ratings, Legal, ...
Porting Costs     → Console Porting, Platform Certification, ...
Marketing Costs   → Creative Materials, Promotional Materials, Media Spend,
                    Marketing T&E, PR Expenses, Events & Showcases, Other Marketing
Reserve           → (no sub-categories)
Contingency       → (no sub-categories)
```

Two derived lookup maps:
- `CAT_TO_GROUP[categoryKey]` → top-level group name
- `CAT_TO_SUBGROUP[categoryKey]` → second-level sub-category name

### Endpoints

#### `GET /projects/:id/ledger`

**Request**
```http
GET /projects/prj_2k9l/ledger?type=game&category=Engineering&sort=invoiceDate&order=desc&limit=50 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Query parameters**
- `type` — `game` (default) or `marketing`
- `category` — filter by exact category key
- `subgroup` — filter by sub-category name
- `status` — filter by status
- `q` — free-text search across `payee`, `description`, `invoice`
- `sort` — column name
- `order` — `asc` or `desc`
- `limit` — page size (default 100, max 500)
- `cursor` — pagination cursor

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "type": "game",
  "filters": {
    "category": "Engineering",
    "status": null,
    "q": null
  },
  "entries": [
    {
      "id": "led_a1b2",
      "invoice": "INV-2026-0142",
      "payee": "Acme Studio Ltd",
      "originalAmount": 12000,
      "originalCurrency": "GBP",
      "totalBilled": 15240,
      "status": "Paid",
      "date": "2026-04-15",
      "invoiceDate": "2026-04-01",
      "category": "Engineering",
      "description": "Lead programmer — April retainer",
      "attachment": {
        "name": "Acme_April_Invoice.pdf",
        "type": "application/pdf",
        "size": 248320,
        "downloadUrl": "/projects/prj_2k9l/ledger/led_a1b2/attachment"
      },
      "allocations": [
        { "id": "alloc_p1q2", "rowId": "row_n3kp", "monthKey": "2026-04", "amount": 15240 }
      ],
      "computed": {
        "allocated": 15240,
        "remaining": 0,
        "reconciliationStatus": "fully_allocated",
        "groupName": "Development Costs",
        "subgroupName": "Salaries"
      },
      "createdAt": "2026-04-16T09:00:00Z",
      "createdBy": "Alex Chen",
      "updatedAt": "2026-04-22T14:30:00Z"
    }
  ],
  "pagination": {
    "total": 142,
    "returned": 50,
    "nextCursor": "eyJvZmYiOjUwfQ=="
  },
  "summary": {
    "totalBilledSum": 285420,
    "byStatus": {
      "Draft": 4,
      "Sent to Finance": 12,
      "Paid": 124,
      "Disputed": 2
    },
    "byReconciliation": {
      "fully_allocated": 118,
      "partial": 8,
      "unallocated": 16
    }
  }
}
```

#### `POST /projects/:id/ledger`

**Request**
```http
POST /projects/prj_2k9l/ledger HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "category": "Engineering",
  "payee": "",
  "originalAmount": 0,
  "originalCurrency": "USD",
  "status": "Draft"
}
```

**Response — 201 Created**
```json
{
  "id": "led_e5f6",
  "invoice": "",
  "payee": "",
  "originalAmount": 0,
  "originalCurrency": "USD",
  "totalBilled": 0,
  "status": "Draft",
  "date": "2026-05-01",
  "invoiceDate": null,
  "category": "Engineering",
  "description": "",
  "attachment": null,
  "allocations": [],
  "computed": {
    "allocated": 0,
    "remaining": 0,
    "reconciliationStatus": "unallocated",
    "groupName": "Development Costs",
    "subgroupName": "Salaries"
  },
  "createdAt": "2026-05-01T17:30:00Z",
  "createdBy": "Alex Chen",
  "auditEntryId": "aud_g7h8"
}
```

#### `PATCH /projects/:id/ledger/:entryId`

**Request**
```http
PATCH /projects/prj_2k9l/ledger/led_e5f6 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "payee": "Localization Studio Ltd",
  "originalAmount": 4500,
  "originalCurrency": "EUR",
  "totalBilled": 4860,
  "invoice": "LOC-2026-007",
  "invoiceDate": "2026-04-25",
  "category": "Localization",
  "description": "FIGS localization, batch 1"
}
```

**Response — 200 OK**
```json
{
  "id": "led_e5f6",
  "payee": "Localization Studio Ltd",
  "originalAmount": 4500,
  "originalCurrency": "EUR",
  "totalBilled": 4860,
  "invoice": "LOC-2026-007",
  "invoiceDate": "2026-04-25",
  "category": "Localization",
  "description": "FIGS localization, batch 1",
  "computed": {
    "allocated": 0,
    "remaining": 4860,
    "reconciliationStatus": "unallocated",
    "groupName": "External Support Costs",
    "subgroupName": "Localization"
  },
  "updatedAt": "2026-05-01T17:35:00Z",
  "auditEntryId": "aud_i9j0"
}
```

**Notes**
- Server-side debouncing: collapse rapid PATCHes within 5-second window into one audit entry.
- Changing `category` recomputes `groupName` and `subgroupName`.
- If `originalCurrency` changes from USD to non-USD, **don't** auto-compute `totalBilled`.

#### `DELETE /projects/:id/ledger/:entryId`

**Request**
```http
DELETE /projects/prj_2k9l/ledger/led_e5f6 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "deletedEntryId": "led_e5f6",
  "removedAllocations": 0,
  "snapshotId": "snap_z1a2",
  "auditEntryId": "aud_k1l2"
}
```

#### `POST /projects/:id/ledger/:entryId/attachment`

**Request**
```http
POST /projects/prj_2k9l/ledger/led_a1b2/attachment HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(file as multipart field "file")
```

**Response — 201 Created**
```json
{
  "entryId": "led_a1b2",
  "attachment": {
    "name": "Acme_April_Invoice.pdf",
    "type": "application/pdf",
    "size": 248320,
    "downloadUrl": "/projects/prj_2k9l/ledger/led_a1b2/attachment",
    "uploadedAt": "2026-05-01T18:00:00Z",
    "uploadedBy": "Alex Chen"
  }
}
```

**Notes**
- File stored in S3 in production.
- File size cap: 10 MB.
- Allowed types: `application/pdf`, `image/png`, `image/jpeg`, `image/webp`.

#### `GET /projects/:id/ledger/:entryId/attachment`

Returns binary stream with appropriate `Content-Type` and `Content-Disposition` headers.

#### `POST /projects/:id/ledger/import`

QuickBooks CSV/XLSX import. Two-step preview/commit pattern.

**Request — preview**
```http
POST /projects/prj_2k9l/ledger/import?action=preview HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(file as multipart field "file")
```

**Response — 200 OK**
```json
{
  "previewId": "lpv_b3c4",
  "fileName": "QB_Export_April_2026.csv",
  "totalRows": 47,
  "newEntries": 38,
  "duplicates": 9,
  "duplicateDetail": [
    {
      "row": 4,
      "fingerprint": "Acme Studio Ltd|2026-04-01|12000|GBP|INV-2026-0142",
      "existingEntryId": "led_a1b2"
    }
  ],
  "newEntryPreview": [
    {
      "tempId": "tmp_001",
      "invoice": "INV-2026-0150",
      "payee": "Compliance Bureau",
      "originalAmount": 5500,
      "originalCurrency": "USD",
      "totalBilled": 5500,
      "invoiceDate": "2026-04-18",
      "category": "Ratings",
      "fingerprint": "Compliance Bureau|2026-04-18|5500|USD|INV-2026-0150"
    }
  ],
  "expiresAt": "2026-05-01T18:30:00Z"
}
```

**Request — commit**
```http
POST /projects/prj_2k9l/ledger/import?action=commit HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "previewId": "lpv_b3c4",
  "skipDuplicates": true,
  "destination": "reconciliation_queue"
}
```

**Response — 200 OK**
```json
{
  "imported": 38,
  "skippedDuplicates": 9,
  "destination": "reconciliation_queue",
  "queuedReconItemIds": ["recon_d5e6", "recon_f7g8"],
  "snapshotId": "snap_h9i0",
  "auditEntryId": "aud_m3n4"
}
```

**Notes**
- `destination`: `"reconciliation_queue"` (default) or `"ledger"`.
- Fingerprint formula: `payee | invoiceDate | originalAmount | originalCurrency | invoice`.
- Auto-snapshot before commit.

#### `POST /projects/:id/ledger/scan-invoice`

Upload invoice file for AI extraction.

**Request**
```http
POST /projects/prj_2k9l/ledger/scan-invoice HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(file as multipart field "file")
```

**Response — 200 OK**
```json
{
  "scanId": "scn_o1p2",
  "fileName": "ContractorInvoice_May.pdf",
  "extractedData": {
    "vendor": "Devon Lee Audio",
    "invoiceNumber": "DLA-2026-12",
    "invoiceDate": "2026-04-30",
    "currency": "USD",
    "total": 6500,
    "lineItems": [
      {
        "id": "li_q3r4",
        "description": "VO direction — Q2 sessions",
        "amount": 4500,
        "include": true,
        "suggestedCategory": "Audio"
      },
      {
        "id": "li_s5t6",
        "description": "Audio mastering — trailer cut",
        "amount": 2000,
        "include": true,
        "suggestedCategory": "Audio"
      }
    ],
    "confidence": "high"
  },
  "warnings": [],
  "createdAt": "2026-05-01T18:45:00Z"
}
```

**Notes**
- Returns draft for review — does **not** create ledger entry yet.
- Permission: `submitInvoices` or `editLedger`.
- Rate-limited per studio.

#### `POST /projects/:id/ledger/:entryId/send-to-finance`

**Request**
```http
POST /projects/prj_2k9l/ledger/led_a1b2/send-to-finance HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "recipients": ["finance@fictions.com"],
  "ccProducer": true,
  "note": "Please process per April payroll cycle."
}
```

**Response — 200 OK**
```json
{
  "entryId": "led_a1b2",
  "status": "Sent to Finance",
  "sentAt": "2026-05-01T18:50:00Z",
  "sentBy": "Alex Chen",
  "emailQueued": true,
  "emailMessageId": "msg_u7v8",
  "auditEntryId": "aud_w9x0"
}
```

### Permissions Summary (Ledger)

| Endpoint | Required permission | Additional gates |
|---|---|---|
| `GET /ledger` | studio member, project access | — |
| `POST /ledger` | `editLedger` | — |
| `PATCH /ledger/:id` | `editLedger` | — |
| `DELETE /ledger/:id` | `editLedger` | Allocated entries require `manageUsers` |
| `POST .../attachment` | `editLedger` | — |
| `GET .../attachment` | studio member | — |
| `POST /ledger/import` | `importCSV` AND `editLedger` | — |
| `POST /ledger/scan-invoice` | `submitInvoices` OR `editLedger` | Rate-limited (suggest 100/day) |
| `POST .../send-to-finance` | `editLedger` | Entry must have `totalBilled > 0` |

---

## Reconciliation

The most operationally important page. Allocates ledger entries to budget grid cells, supports closing months, surfaces unallocated entries.

### Editable Fields

The "fields" are not really persistent inputs — they're transient working state.

#### Working State (transient)

| Field | Type | Storage |
|---|---|---|
| Selected invoice | Reference | `allocModal` (one ledger entry ID at a time) |
| Selected month for grid view | Month key | `allocMonthKey` |
| Pending allocation map | `{rowId: amount}` | `pendingAlloc` (temporary) |
| "Show all rows" toggle (per group) | Boolean | `reconShowAll[groupName]` |
| Recon tab filter | Month key or "all" | `reconTab` |

#### Persistent Edits

Allocations are created in batches when the user clicks Commit. Each allocation:

| Field | Storage path | Type |
|---|---|---|
| `id` | `allocation.id` | Generated |
| `rowId` | `allocation.rowId` | FK to grid row |
| `monthKey` | `allocation.monthKey` | YYYY-MM |
| `amount` | `allocation.amount` | Number |
| Stored as | `entry.allocations[]` | Array on parent ledger entry |

Closed months:

| Field | Storage path |
|---|---|
| Closed month | `project.closedMonths[monthKey] = {closedAt, closedBy}` |

#### Page-Level Actions

| Action | Effect |
|---|---|
| Click an unallocated invoice | Sets `allocModal`; defaults `allocMonthKey` to invoice month |
| Click a budget cell | Adds row to `pendingAlloc` with auto-suggested amount |
| Adjust pending amount | Inline number input |
| Quick allocate by subsection | Distributes invoice remainder proportionally |
| Commit | Persists allocations; if pending != remaining, triggers mismatch confirm |
| Adjust grid on commit | Bumps `row.live[mKey]`; creates `changeLog` batch (queued for amendment review) |
| Remove existing allocation | Direct delete |
| Close month | Sets `closedMonths[mKey]` |
| Reopen month | Removes `closedMonths[mKey]` |

### Calculated Fields

| Field | Formula |
|---|---|
| `allAllocations` | `flatten(ledger[].allocations[])` with `ledgerId` annotated |
| `cellAllocated[rowId_monthKey]` | `Σ allocations[].amount` keyed by row+month |
| `entryAllocated[ledgerId]` | `Σ entry.allocations[].amount` per entry |
| `unallocated[]` | `ledger.filter(e => total > 0 && allocated < total - 0.01)` |
| `fullyAllocated[]` | `ledger.filter(e => total > 0 && allocated >= total - 0.01)` |
| `totalLedger` | `Σ ledger[].totalBilled` |
| `totalAllocatedAmt` | `Σ entryAllocated[]` |
| `closedCount` | `Object.keys(closedMonths).length` |
| Per-cell `budgeted` | `row.live[selMonth]` |
| Per-cell `cellRemaining` | `budgeted − cellAllocated[rowId_selMonth]` |
| `selRemaining` | `selTotal − selUsed` |
| `pendingTotal` | `Σ pendingAlloc[]` |
| `mismatch diff` (commit-time) | `\|selRemaining − pendingTotal\|` |
| Quick-allocate share (per row) | `(row.budgeted / totalSubsectionBudgeted) × selRemaining` |
| `unallocMonths[]` | `[...new Set(unallocated.map(e => e.invoiceDate.slice(0, 7)))]` |

### Endpoints

#### `GET /projects/:id/reconciliation`

**Request**
```http
GET /projects/prj_2k9l/reconciliation HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "unallocatedCount": 16,
    "allocated": { "amount": 145320, "ledgerTotal": 285420 },
    "monthsClosed": 9,
    "totalMonths": 36,
    "matchedEntries": { "matched": 118, "withTotal": 134 }
  },
  "unallocated": [
    {
      "id": "led_c3d4",
      "payee": "Pat Singh",
      "invoice": "FREELANCE-204",
      "invoiceDate": "2026-04-15",
      "category": "Engineering",
      "totalBilled": 8000,
      "allocated": 0,
      "remaining": 8000
    }
  ],
  "unallocMonths": ["2026-03", "2026-04"],
  "closedMonths": {
    "2025-08": { "closedAt": "2025-09-05T10:00:00Z", "closedBy": "Alex Chen" },
    "2025-09": { "closedAt": "2025-10-04T11:30:00Z", "closedBy": "Alex Chen" }
  },
  "cellAllocations": {
    "row_n3kp_2026-04": 15240,
    "row_n3kp_2026-03": 18000,
    "row_q4mr_2026-04": 8000
  }
}
```

#### `GET /projects/:id/reconciliation/grid/:monthKey`

**Request**
```http
GET /projects/prj_2k9l/reconciliation/grid/2026-04 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "monthKey": "2026-04",
  "isClosed": false,
  "rows": [
    {
      "id": "row_n3kp",
      "name": "Lead Programmer — Pat Singh",
      "groupId": "devcosts",
      "groupName": "Development Costs",
      "groupColor": "#6366f1",
      "sectionId": "devfees",
      "sectionName": "Developer Fees",
      "subsectionId": "employees",
      "subsectionName": "Employees",
      "budgeted": 18500,
      "allocated": 15240,
      "remaining": 3260
    }
  ]
}
```

#### `POST /projects/:id/reconciliation/allocate`

**Request — straightforward case**
```http
POST /projects/prj_2k9l/reconciliation/allocate HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "ledgerId": "led_c3d4",
  "monthKey": "2026-04",
  "allocations": [
    { "rowId": "row_q4mr", "amount": 5000 },
    { "rowId": "row_n3kp", "amount": 3000 }
  ],
  "adjustGrid": false
}
```

**Response — 200 OK**
```json
{
  "ledgerId": "led_c3d4",
  "createdAllocations": [
    { "id": "alloc_p3q4", "rowId": "row_q4mr", "monthKey": "2026-04", "amount": 5000 },
    { "id": "alloc_r5s6", "rowId": "row_n3kp", "monthKey": "2026-04", "amount": 3000 }
  ],
  "ledger": {
    "id": "led_c3d4",
    "totalBilled": 8000,
    "allocated": 8000,
    "remaining": 0,
    "reconciliationStatus": "fully_allocated"
  },
  "gridChangeLog": null,
  "auditEntryId": "aud_t7u8"
}
```

**Request — mismatch with `adjustGrid: true`**
```http
POST /projects/prj_2k9l/reconciliation/allocate HTTP/1.1
Content-Type: application/json

{
  "ledgerId": "led_y3z4",
  "monthKey": "2026-04",
  "allocations": [
    { "rowId": "row_x4y5", "amount": 6500 }
  ],
  "adjustGrid": true,
  "note": "Compliance Bureau invoice came in $1000 over original budget — animator's overage is offset by lower QA cost."
}
```

**Response — 200 OK**
```json
{
  "ledgerId": "led_y3z4",
  "createdAllocations": [
    { "id": "alloc_v9w0", "rowId": "row_x4y5", "monthKey": "2026-04", "amount": 6500 }
  ],
  "ledger": {
    "id": "led_y3z4",
    "totalBilled": 5500,
    "allocated": 6500,
    "remaining": -1000,
    "reconciliationStatus": "fully_allocated"
  },
  "gridChangeLog": {
    "id": "bch_a1b2",
    "status": "pending",
    "submittedBy": "Alex Chen",
    "submittedAt": "2026-05-01T19:00:00Z",
    "source": "reconcile",
    "note": "Compliance Bureau invoice came in $1000 over original budget…",
    "changes": [
      { "rowId": "row_x4y5", "rowName": "Compliance — Ratings", "monthKey": "2026-04", "oldValue": 5500, "newValue": 6500 }
    ]
  },
  "auditEntryId": "aud_x1y2"
}
```

**Notes**
- Prototype's commit logic only bumps cells where `totalAllocForCell > currentVal || currentVal === 0`.
- `adjustGrid: false` with mismatch returns `409 Conflict`.
- `gridChangeLog` batch surfaces on Amendments page.

**Validation**
- All `monthKey`s must equal request-level `monthKey`.
- Month must not be closed.
- Each `rowId` must exist.
- `amount > 0`.
- `Σ amounts ≤ ledger.totalBilled` unless `adjustGrid: true`.

#### `DELETE /projects/:id/reconciliation/allocations/:allocationId`

**Request**
```http
DELETE /projects/prj_2k9l/reconciliation/allocations/alloc_p3q4 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "deletedAllocationId": "alloc_p3q4",
  "ledgerId": "led_c3d4",
  "ledger": {
    "totalBilled": 8000,
    "allocated": 3000,
    "remaining": 5000,
    "reconciliationStatus": "partial"
  },
  "auditEntryId": "aud_z3a4"
}
```

#### `POST /projects/:id/reconciliation/auto-match`

**Request**
```http
POST /projects/prj_2k9l/reconciliation/auto-match HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "monthKey": "2026-04",
  "tolerance": 0.01,
  "matchStrategy": "exact_amount"
}
```

**Response — 200 OK**
```json
{
  "monthKey": "2026-04",
  "suggestions": [
    {
      "ledgerId": "led_c3d4",
      "ledgerPayee": "Pat Singh",
      "ledgerTotal": 8000,
      "matchedRowId": "row_n3kp",
      "matchedRowName": "Lead Programmer — Pat Singh",
      "matchedBudgeted": 8000,
      "confidence": "high",
      "reason": "Exact amount match; payee name matches row name"
    }
  ],
  "unmatched": [
    {
      "ledgerId": "led_z9a8",
      "ledgerPayee": "Localization Studio Ltd",
      "ledgerTotal": 4860,
      "reason": "No exact amount match in this month"
    }
  ]
}
```

**Match strategies:**
- `exact_amount` — invoice total equals row's budgeted value
- `payee_name` — payee matches row's role/name field
- `category` — invoice category matches subsection mapping
- `combined` — weighted score across all

**Request — commit**
```http
POST /projects/prj_2k9l/reconciliation/auto-match/commit HTTP/1.1
Content-Type: application/json

{
  "monthKey": "2026-04",
  "approvedSuggestions": ["led_c3d4", "led_y3z4"]
}
```

**Response — 200 OK**
```json
{
  "appliedCount": 2,
  "createdAllocations": 2,
  "skippedSuggestions": 0,
  "auditEntryId": "aud_b5c6"
}
```

#### `POST /projects/:id/reconciliation/months/:monthKey/close`

**Request**
```http
POST /projects/prj_2k9l/reconciliation/months/2026-03/close HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "monthKey": "2026-03",
  "closedAt": "2026-05-01T19:30:00Z",
  "closedBy": "Alex Chen",
  "warnings": [
    {
      "type": "unallocated_entries",
      "message": "3 ledger entries with invoiceDate in 2026-03 are not fully allocated.",
      "entryIds": ["led_d7e8", "led_f9g0", "led_h1i2"]
    }
  ],
  "auditEntryId": "aud_d7e8"
}
```

#### `DELETE /projects/:id/reconciliation/months/:monthKey/close`

**Response — 200 OK**
```json
{
  "monthKey": "2026-03",
  "reopenedAt": "2026-05-01T19:45:00Z",
  "reopenedBy": "Alex Chen",
  "auditEntryId": "aud_f9g0"
}
```

### Permissions Summary (Reconciliation)

| Endpoint | Required permission | Additional gates |
|---|---|---|
| `GET /reconciliation` | studio member, project access | — |
| `GET /reconciliation/grid/:monthKey` | studio member, project access | — |
| `POST /reconciliation/allocate` | `editLedger` | If `adjustGrid: true`, also `editBudget`; month must not be closed |
| `DELETE /reconciliation/allocations/:id` | `editLedger` | Source month must not be closed |
| `POST /reconciliation/auto-match` | `editLedger` | — |
| `POST /reconciliation/auto-match/commit` | `editLedger` | — |
| `POST .../months/:key/close` | `editLedger` | — |
| `DELETE .../months/:key/close` | `editLedger` | — |

---

## Invoice Queue

The intake pipeline for invoices uploaded by anyone. They wait until reviewed; on approval, ledger entry is created.

### Editable Fields

#### Per-Invoice Queue Entry

| Field | Type | Storage path |
|---|---|---|
| File | File upload | `aux.invoiceQueue[].fileData` (base64 in prototype, S3 in production) |
| `submittedBy` | Text | Auto-set from auth context |
| `note` | Text | `aux.invoiceQueue[].note` (optional) |
| `status` | Enum | `pending` / `approved` / `rejected` |

#### Invoice Review Modal

AI-extracted data is fully editable before approval:

| Field | Type | Storage path |
|---|---|---|
| Vendor | Text | `extractedData.vendor` |
| Invoice Number | Text | `extractedData.invoiceNumber` |
| Invoice Date | Date | `extractedData.date` |
| Currency | Dropdown | `extractedData.currency` |
| Total | Number | `extractedData.total` |
| Line Items (per row) | Description / Amount / Include checkbox / Suggested category | `extractedData.lineItems[]` |
| Final category assignment | Picker | Per-line-item, before commit |

#### Page-Level Actions

| Action | Effect |
|---|---|
| Upload Invoice | Creates queue entry; status `pending` |
| Review (per pending item) | Opens review modal with AI-extracted data |
| Approve (in review modal) | Creates ledger entries from included line items |
| Reject | Sets status → `rejected` |

### Calculated Fields

| Field | Formula |
|---|---|
| `pending` | `invoiceQueue.filter(q => q.status === "pending")` |
| `processed` | `invoiceQueue.filter(q => q.status !== "pending")` |
| Pending count (badge) | `pending.length` |
| Processed count (badge) | `processed.length` |
| Per-line-item `included total` | `Σ lineItems.filter(li => li.include).amount` |
| `mediaType` icon | `📄` for PDF, `🖼️` for image |
| `canReview` | `perms.approveInvoices \|\| perms.editLedger` |

### Endpoints

#### `GET /projects/:id/invoices`

**Request**
```http
GET /projects/prj_2k9l/invoices?status=pending HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Query parameters**
- `status` — `pending` / `approved` / `rejected` / `all` (default `all`)
- `submittedBy` — filter by submitter
- `limit`, `cursor` — pagination

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "pending": 3,
    "approved": 18,
    "rejected": 2
  },
  "items": [
    {
      "id": "inv_a1b2",
      "fileName": "ContractorInvoice_May.pdf",
      "mediaType": "application/pdf",
      "fileSize": 248320,
      "downloadUrl": "/projects/prj_2k9l/invoices/inv_a1b2/file",
      "submittedBy": "Jamie Rivera",
      "submittedAt": "2026-04-28T13:45:00Z",
      "submitterRole": "developer",
      "status": "pending",
      "note": "Animator invoice for May milestone deliverables.",
      "extractedData": {
        "vendor": "Devon Lee Audio",
        "invoiceNumber": "DLA-2026-12",
        "invoiceDate": "2026-04-30",
        "currency": "USD",
        "total": 6500,
        "lineItems": [
          {
            "id": "li_q3r4",
            "description": "VO direction — Q2 sessions",
            "amount": 4500,
            "include": true,
            "suggestedCategory": "Audio"
          }
        ],
        "confidence": "high"
      }
    },
    {
      "id": "inv_c3d4",
      "fileName": "QA_Vendor_Invoice.pdf",
      "mediaType": "application/pdf",
      "fileSize": 184230,
      "submittedBy": "Alex Chen",
      "submittedAt": "2026-04-29T09:00:00Z",
      "submitterRole": "admin",
      "status": "approved",
      "reviewedBy": "Sam Park",
      "reviewedAt": "2026-04-29T11:30:00Z",
      "createdLedgerEntryIds": ["led_n5p6", "led_q7r8"]
    }
  ],
  "pagination": {
    "total": 23,
    "returned": 23,
    "nextCursor": null
  }
}
```

#### `POST /projects/:id/invoices`

**Request**
```http
POST /projects/prj_2k9l/invoices HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(file as multipart field "file"; optional "note" text field)
```

**Response — 201 Created**
```json
{
  "id": "inv_e5f6",
  "fileName": "ContractorInvoice_May.pdf",
  "mediaType": "application/pdf",
  "fileSize": 248320,
  "downloadUrl": "/projects/prj_2k9l/invoices/inv_e5f6/file",
  "submittedBy": "Alex Chen",
  "submittedAt": "2026-05-01T20:00:00Z",
  "status": "pending",
  "note": "May milestone audio invoice",
  "extractedData": {
    "vendor": "Devon Lee Audio",
    "invoiceNumber": "DLA-2026-13",
    "invoiceDate": "2026-05-01",
    "currency": "USD",
    "total": 6500,
    "lineItems": [
      {
        "id": "li_t9u0",
        "description": "VO direction — Q2 sessions",
        "amount": 4500,
        "include": true,
        "suggestedCategory": "Audio"
      }
    ],
    "confidence": "high"
  },
  "auditEntryId": "aud_v1w2"
}
```

**Notes**
- File stored in S3.
- AI extraction runs synchronously; large files return `202 Accepted`.
- File size cap: 10 MB. Allowed types: PDF, PNG, JPG, WEBP.
- Permission: `submitInvoices` or `editLedger`.

#### `PATCH /projects/:id/invoices/:invoiceId`

**Request**
```http
PATCH /projects/prj_2k9l/invoices/inv_e5f6 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "extractedData": {
    "vendor": "Devon Lee Audio LLC",
    "invoiceDate": "2026-04-30",
    "lineItems": [
      {
        "id": "li_t9u0",
        "description": "VO direction — Q2 sessions (revised)",
        "amount": 4800,
        "include": true,
        "suggestedCategory": "Audio"
      },
      {
        "id": "li_x3y4",
        "description": "Studio time — additional",
        "amount": 1700,
        "include": true,
        "suggestedCategory": "Audio"
      }
    ]
  }
}
```

**Response — 200 OK**
```json
{
  "id": "inv_e5f6",
  "extractedData": {
    "vendor": "Devon Lee Audio LLC",
    "invoiceDate": "2026-04-30",
    "lineItems": [
      { "id": "li_t9u0", "description": "VO direction — Q2 sessions (revised)", "amount": 4800, "include": true, "suggestedCategory": "Audio" },
      { "id": "li_x3y4", "description": "Studio time — additional", "amount": 1700, "include": true, "suggestedCategory": "Audio" }
    ],
    "total": 6500
  },
  "updatedAt": "2026-05-01T20:15:00Z",
  "auditEntryId": "aud_z5a6"
}
```

#### `POST /projects/:id/invoices/:invoiceId/approve`

**Request**
```http
POST /projects/prj_2k9l/invoices/inv_e5f6/approve HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "lineItemAssignments": [
    { "lineItemId": "li_t9u0", "category": "Audio", "createSeparateEntry": true },
    { "lineItemId": "li_x3y4", "category": "Audio", "createSeparateEntry": false }
  ],
  "consolidateInto": true,
  "approvalNote": "Approved per producer review."
}
```

**Response — 200 OK**
```json
{
  "invoiceId": "inv_e5f6",
  "status": "approved",
  "reviewedBy": "Sam Park",
  "reviewedAt": "2026-05-01T20:30:00Z",
  "approvalNote": "Approved per producer review.",
  "createdLedgerEntryIds": ["led_b7c8"],
  "ledgerEntries": [
    {
      "id": "led_b7c8",
      "payee": "Devon Lee Audio LLC",
      "invoice": "DLA-2026-13",
      "invoiceDate": "2026-04-30",
      "originalAmount": 6500,
      "originalCurrency": "USD",
      "totalBilled": 6500,
      "category": "Audio",
      "description": "VO direction — Q2 sessions (revised); Studio time — additional",
      "status": "Draft",
      "attachment": {
        "name": "ContractorInvoice_May.pdf",
        "downloadUrl": "/projects/prj_2k9l/ledger/led_b7c8/attachment"
      }
    }
  ],
  "auditEntryId": "aud_d7e8"
}
```

**Notes**
- Original invoice file automatically attached to new ledger entry.
- Default `status` for created entry is `Draft`.
- Invoice queue item preserved with `status: approved` for audit.

#### `POST /projects/:id/invoices/:invoiceId/reject`

**Request**
```http
POST /projects/prj_2k9l/invoices/inv_e5f6/reject HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "reason": "Wrong project — please resubmit to Project Nightfall."
}
```

**Response — 200 OK**
```json
{
  "invoiceId": "inv_e5f6",
  "status": "rejected",
  "reviewedBy": "Sam Park",
  "reviewedAt": "2026-05-01T20:35:00Z",
  "rejectionReason": "Wrong project — please resubmit to Project Nightfall.",
  "auditEntryId": "aud_f9g0"
}
```

#### `GET /projects/:id/invoices/:invoiceId/file`

Returns binary stream with appropriate `Content-Type` and `Content-Disposition`.

#### `POST /projects/:id/invoices/:invoiceId/rerun-ai`

**Request**
```http
POST /projects/prj_2k9l/invoices/inv_e5f6/rerun-ai HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "invoiceId": "inv_e5f6",
  "newExtractedData": {
    "vendor": "Devon Lee Audio",
    "invoiceNumber": "DLA-2026-13",
    "invoiceDate": "2026-04-30",
    "currency": "USD",
    "total": 6500,
    "lineItems": [
      { "id": "li_h1i2", "description": "Voice over direction", "amount": 4500, "suggestedCategory": "Audio", "include": true },
      { "id": "li_j3k4", "description": "Audio mastering", "amount": 2000, "suggestedCategory": "Audio", "include": true }
    ],
    "confidence": "high"
  },
  "currentExtractedData": {
    "vendor": "Devon Lee Audio LLC"
  },
  "applied": false
}
```

### Permissions Summary (Invoice Queue)

| Endpoint | Required permission | Additional gates |
|---|---|---|
| `GET /invoices` | studio member, project access | Developers see only `submittedBy === devName` |
| `POST /invoices` | `submitInvoices` OR `editLedger` | File size ≤ 10 MB; rate-limited |
| `PATCH /invoices/:id` | `approveInvoices` OR `editLedger` | Item must be `pending` |
| `POST /invoices/:id/approve` | `approveInvoices` OR `editLedger` | Item must be `pending`; at least one line item included |
| `POST /invoices/:id/reject` | `approveInvoices` OR `editLedger` | Item must be `pending` |
| `GET /invoices/:id/file` | studio member, project access | — |
| `POST /invoices/:id/rerun-ai` | `approveInvoices` OR `editLedger` | Rate-limited |

### Cross-Cutting WebSocket Events

Single channel: `projects/:id/financial`

| Event | Triggered by |
|---|---|
| `ledger.entry_created` | New ledger entry |
| `ledger.entry_updated` | PATCH to ledger entry |
| `ledger.entry_deleted` | DELETE |
| `reconciliation.allocation_created` | Successful allocate |
| `reconciliation.allocation_removed` | Allocation deleted |
| `reconciliation.month_closed` | Month close |
| `reconciliation.month_reopened` | Month reopen |
| `invoice.queued` | Upload |
| `invoice.approved` | Approval |
| `invoice.rejected` | Rejection |

---


# Sales & Analytics

## Sales Dashboard

The aggregate view across all platforms.

### Editable Fields

The Sales Dashboard itself is **read-only** — it visualizes data uploaded elsewhere. The only "editable" surface is the data import that happens via per-platform pages.

| Field | Type | Storage path |
|---|---|---|
| (none — display only) | — | Reads from `aux.salesData[]` and `aux.wishlistData[]` |

### Calculated Fields

#### Top KPI Strip

| Field | Formula |
|---|---|
| `totalRevenue` | `Σ salesData[].revenue` |
| `totalUnits` | `Σ salesData[].units` |
| `totalWishlists` | `Σ salesData[].wishlists + Σ wishlistData[].adds` |
| `avgRevenuePerUnit` | `totalRevenue / totalUnits` |

#### Wishlist Metrics

| Field | Formula |
|---|---|
| `totalWlAdds` | `Σ wishlistData[].adds` |
| `totalWlDeletes` | `Σ wishlistData[].deletes` |
| `totalWlPurchases` | `Σ wishlistData[].purchases` |
| `wlConvRate` | `totalWlPurchases / totalWlAdds × 100` |

#### Refunds & Quality

| Field | Formula |
|---|---|
| `totalRefunds` | `Σ salesData[].refunds` |
| `refundRate` | `totalRefunds / totalUnits × 100` |

#### Per-Platform Breakdown

| Field | Formula |
|---|---|
| `byPlatform[platform]` | Group-by reduction: `{revenue, units, wishlists, refunds}` |
| `revPct` per platform | `(platform.revenue / totalRevenue) × 100` |
| `unitPct` per platform | `(platform.units / totalUnits) × 100` |
| `pieRevData` | Filter platforms with `revenue > 0`, format for Recharts |
| `pieUnitData` | Filter platforms with `units > 0` |

#### Time-Series

| Field | Formula |
|---|---|
| `byMonth[month]` | Group-by reduction over `salesData` keyed by `e.date.slice(0, 7)` |
| `monthlyData[]` | `Object.values(byMonth).sort((a, b) => a.month.localeCompare(b.month))` |
| `cumData[]` | Running cumulative revenue across `monthlyData` |
| `wlByDay[]` | Per-day wishlist `{adds, deletes, net}` |
| `wlCumData[]` | Running cumulative net wishlists |

#### Regional Breakdown

| Field | Formula |
|---|---|
| `byRegion[region]` | Group-by reduction: `{revenue, units}` |
| `regionData[]` | Top 12 regions sorted by `revenue` descending |

#### ROI Comparison

| Field | Formula |
|---|---|
| `totalBudget` | `greenlitAll` (from project) |
| `budgetROI` | `((totalRevenue − totalBudget) / totalBudget) × 100` |

### Endpoint

#### `GET /projects/:id/sales`

**Request**
```http
GET /projects/prj_2k9l/sales?from=2026-01-01&to=2026-04-30 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Query parameters**
- `from` / `to` — date range filter
- `platform` — filter to a single platform
- `granularity` — `month` (default) or `day`

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "filters": {
    "from": "2026-01-01",
    "to": "2026-04-30",
    "platform": null
  },
  "summary": {
    "totalRevenue": 3245890,
    "totalUnits": 87421,
    "totalWishlists": 142350,
    "totalRefunds": 1842,
    "avgRevenuePerUnit": 37.13,
    "refundRate": 2.11,
    "wlConvRate": 8.42,
    "budgetROI": -66.71,
    "totalBudget": 9750000
  },
  "byPlatform": [
    {
      "platform": "steam",
      "label": "Steam",
      "color": "#1b2838",
      "revenue": 1842500,
      "units": 52340,
      "wishlists": 98420,
      "refunds": 1102,
      "revPct": 56.77,
      "unitPct": 59.87
    },
    {
      "platform": "playstation",
      "label": "PlayStation",
      "color": "#003791",
      "revenue": 720340,
      "units": 18250,
      "wishlists": 0,
      "refunds": 312,
      "revPct": 22.19,
      "unitPct": 20.87
    }
  ],
  "monthly": [
    {
      "month": "2026-01",
      "total": 1024850,
      "units": 28420,
      "byPlatform": { "steam": 612300, "playstation": 245820, "xbox": 166730, "switch": 0, "epic": 0 }
    }
  ],
  "cumulative": [
    { "month": "2026-01", "cumRev": 1024850 },
    { "month": "2026-04", "cumRev": 3245890 }
  ],
  "byRegion": [
    { "region": "United States", "revenue": 1248320, "units": 32420 },
    { "region": "United Kingdom", "revenue": 412580, "units": 11240 }
  ],
  "wishlists": {
    "totalAdds": 142350,
    "totalDeletes": 12420,
    "totalPurchases": 11984,
    "convRate": 8.42,
    "monthly": [
      { "month": "2026-01", "adds": 38420, "deletes": 2840 }
    ],
    "cumulativeNet": [
      { "date": "2026-01-01", "cumulative": 1240 }
    ]
  },
  "lastUploadedAt": "2026-04-30T22:00:00Z"
}
```

---

## Per-Platform Pages

Five near-identical pages: `sales_steam`, `sales_xbox`, `sales_ps`, `sales_switch`, `sales_epic`. Each accepts platform-specific CSV uploads.

### Editable Fields

The only editable surface is the **CSV upload**.

| Field | Type | Storage path |
|---|---|---|
| Sales CSV | File | Each row parsed into `aux.salesData[]` |
| Wishlist CSV (Steam only) | File | `aux.wishlistData[]` |

Platform mapping (line 8039):
```
sales_steam   → "steam"
sales_xbox    → "xbox"
sales_ps      → "playstation"
sales_switch  → "switch"
sales_epic    → "epic"
```

### Calculated Fields

Same as Sales Dashboard, but filtered to one platform.

### Endpoints

#### `POST /projects/:id/sales/import/:platform`

**Request**
```http
POST /projects/prj_2k9l/sales/import/steam HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(file as multipart field "file")
```

**Path parameter** — `:platform` is one of `steam`, `xbox`, `playstation`, `switch`, `epic`.

**Query parameters**
- `mode` — `append` (default) or `replace_platform_data`

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "platform": "steam",
  "fileName": "Steam_Sales_April_2026.csv",
  "imported": {
    "salesRows": 28,
    "wishlistRows": 0
  },
  "duplicatesSkipped": 0,
  "warnings": [],
  "summary": {
    "platformTotalRevenue": 1842500,
    "platformTotalUnits": 52340,
    "platformWishlists": 98420
  },
  "importedAt": "2026-05-01T20:30:00Z",
  "importedBy": "Alex Chen",
  "snapshotId": "snap_a1b2",
  "auditEntryId": "aud_c3d4"
}
```

**Response — 200 OK with warnings**
```json
{
  "projectId": "prj_2k9l",
  "platform": "steam",
  "fileName": "Steam_Sales_April_2026.csv",
  "imported": {
    "salesRows": 24,
    "wishlistRows": 0
  },
  "duplicatesSkipped": 4,
  "warnings": [
    {
      "row": 8,
      "issue": "Date format unrecognized",
      "raw": "Apr-2026"
    },
    {
      "row": 12,
      "issue": "Negative revenue value (refund?)",
      "raw": "-89.99"
    }
  ],
  "summary": { "platformTotalRevenue": 1742500 }
}
```

**Notes**
- Each platform has distinct CSV schema. Steam includes game ID, country, units, gross revenue, refunds. Xbox's format is entirely different.
- Backend should have per-platform parser modules.
- Duplicate detection: fingerprint = `platform | date | region | units | revenue`.
- File size cap: 10 MB.

#### `POST /projects/:id/sales/wishlist-import/steam`

**Request**
```http
POST /projects/prj_2k9l/sales/wishlist-import/steam HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(file as multipart field "file")
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "platform": "steam",
  "fileName": "Steam_Wishlist_April.csv",
  "imported": {
    "wishlistRows": 30
  },
  "summary": {
    "totalAdds": 38420,
    "totalDeletes": 2840,
    "totalPurchases": 4120,
    "netChange": 35580
  },
  "importedAt": "2026-05-01T20:35:00Z",
  "auditEntryId": "aud_e5f6"
}
```

#### `GET /projects/:id/sales/:platform`

Returns platform-filtered sales data — same shape as `GET /sales` but pre-filtered.

#### `DELETE /projects/:id/sales/:platform`

**Request**
```http
DELETE /projects/prj_2k9l/sales/steam HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "platform": "steam",
  "deletedRows": 487,
  "deletedWishlistRows": 142,
  "snapshotId": "snap_g7h8",
  "auditEntryId": "aud_i9j0"
}
```

### Permissions Summary (Sales)

| Endpoint | Required permission |
|---|---|
| `GET /sales` | studio member, project access |
| `GET /sales/:platform` | studio member, project access |
| `POST /sales/import/:platform` | `editSales` |
| `POST /sales/wishlist-import/steam` | `editSales` |
| `DELETE /sales/:platform` | `editSales` AND `deleteRows` |

---

## Sales Intelligence (Promos & Media)

Two-tab analytical layer: Pricing & Promotions (auto-detects sale periods) and Paid Media (correlates ad spend with revenue).

### Editable Fields

#### Promo Period Names

| Field | Type | Storage path |
|---|---|---|
| Period name (per detected period) | Text | `aux.promoData[periodKey].name` |

The periods themselves are auto-detected — only their human-readable names are user-editable.

#### Other Surfaces

The Media tab is fully read-only — visualizes ledger entries (categorized as marketing) against sales data.

### Calculated Fields

#### Promos Tab

| Field | Formula |
|---|---|
| `pricesWithUnits[]` | Per month: `{month, units, revenue, effPrice: revenue/units}` |
| `medianPrice` | Median of `pricesWithUnits[].effPrice` (the baseline retail) |
| `threshold` | `medianPrice × 0.9` (10% below baseline) |
| `detectedPeriods[]` | Contiguous runs of months where `effPrice < threshold` |
| `periodStats[]` per detected period | `{startMonth, endMonth, months[], avgPrice, discount, rev, units, revPerMonth, revLift, unitLift}` |
| `baseRevPerMonth` | Average monthly revenue across non-sale months |
| `baseUnitsPerMonth` | Average monthly units across non-sale months |

#### Media Tab

| Field | Formula |
|---|---|
| `mktgEntries[]` | `ledger.filter(e => CAT_TO_GROUP[e.category] === "Marketing Costs")` |
| `mktgByMonth[month]` | `{spend, items}` keyed by `e.invoiceDate.slice(0, 7)` |
| `totalMediaSpend` | `Σ mktgEntries[].totalBilled` |
| `totalSalesRev` | `Σ salesData[].revenue` |
| `totalSalesUnits` | `Σ salesData[].units` |
| `roas` | `totalSalesRev / totalMediaSpend` (return on ad spend) |
| `cpa` | `totalMediaSpend / totalSalesUnits` (cost per acquisition) |
| `chartWithMedia[]` | `monthlyData` joined with `mktgByMonth` |
| Per-month ROAS | `monthRevenue / monthSpend` |
| Per-month CPA | `monthSpend / monthUnits` |

### Endpoints

#### `GET /projects/:id/sales/intelligence/promos`

**Request**
```http
GET /projects/prj_2k9l/sales/intelligence/promos?threshold=0.10 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Query parameters**
- `threshold` — discount threshold for sale detection (default 0.10 = 10%)
- `from` / `to` — date range

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "config": {
    "threshold": 0.10,
    "medianPrice": 39.99,
    "saleThreshold": 35.99
  },
  "summary": {
    "detectedSaleCount": 3,
    "avgUnitLift": 124.0,
    "avgDiscount": 28.5,
    "baseRevPerMonth": 142500,
    "baseUnitsPerMonth": 3820
  },
  "monthlyAnalysis": [
    {
      "month": "2026-01",
      "units": 4250,
      "revenue": 169575,
      "effPrice": 39.90,
      "vsBase": -0.22,
      "isSale": false
    },
    {
      "month": "2026-03",
      "units": 8420,
      "revenue": 252600,
      "effPrice": 30.00,
      "vsBase": -24.98,
      "isSale": true
    }
  ],
  "detectedPeriods": [
    {
      "key": "2026-03",
      "name": "Spring Sale",
      "startMonth": "2026-03",
      "endMonth": "2026-03",
      "months": ["2026-03"],
      "avgPrice": 30.00,
      "discount": 24.98,
      "rev": 252600,
      "units": 8420,
      "revPerMonth": 252600,
      "revLift": 77.26,
      "unitLift": 120.42
    },
    {
      "key": "2026-06_2026-07",
      "name": "",
      "startMonth": "2026-06",
      "endMonth": "2026-07",
      "months": ["2026-06", "2026-07"],
      "avgPrice": 27.99,
      "discount": 30.00,
      "rev": 580200,
      "units": 20730,
      "revPerMonth": 290100,
      "revLift": 103.58,
      "unitLift": 171.20
    }
  ]
}
```

#### `PATCH /projects/:id/sales/intelligence/promos/:periodKey`

**Request**
```http
PATCH /projects/prj_2k9l/sales/intelligence/promos/2026-03 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "name": "Spring Awakening Sale"
}
```

**Response — 200 OK**
```json
{
  "periodKey": "2026-03",
  "name": "Spring Awakening Sale",
  "updatedAt": "2026-05-01T21:00:00Z",
  "auditEntryId": "aud_k1l2"
}
```

#### `GET /projects/:id/sales/intelligence/media`

**Request**
```http
GET /projects/prj_2k9l/sales/intelligence/media HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "totalMediaSpend": 384200,
    "totalSalesRev": 3245890,
    "totalSalesUnits": 87421,
    "roas": 8.45,
    "cpa": 4.40,
    "mediaEntries": 27
  },
  "monthly": [
    {
      "month": "2026-01",
      "mediaSpend": 84200,
      "revenue": 1024850,
      "units": 28420,
      "roas": 12.17,
      "cpa": 2.96,
      "items": ["Steam wishlist boost", "PR push — IGN", "YouTube creator program"]
    },
    {
      "month": "2026-02",
      "mediaSpend": 142500,
      "revenue": 845200,
      "units": 21340,
      "roas": 5.93,
      "cpa": 6.68,
      "items": ["TGS booth", "Influencer campaign batch 2"]
    }
  ]
}
```

### Permissions Summary (Sales Intelligence)

| Endpoint | Required permission |
|---|---|
| `GET /sales/intelligence/promos` | studio member, project access |
| `PATCH /sales/intelligence/promos/:periodKey` | `editSales` |
| `GET /sales/intelligence/media` | studio member, project access |

---


# Reporting Layer

These are the **reporting layer** of the application. Common shape: read-only views over data edited elsewhere.

## Variance

The 5-column variance report explicitly called for in the brief.

### Editable Fields

**None.** Pure read-only report.

### Calculated Fields

| Field | Formula |
|---|---|
| `elapsedMonths` | Count of months in `msLive` whose `key + "-01"` ≤ today |
| `actuals` (per group/section) | `Σ groupTotal/sectionTotal("live", m.key)` for months indexed `0..elapsedMonths−1` |
| `remaining` (per group/section) | `Σ groupTotal/sectionTotal("live", m.key)` for months indexed `elapsedMonths..end` |
| `projected` | `actuals + remaining` |
| `greenlit` (per group/section) | `Σ groupTotal/sectionTotal("greenlit", m.key)` over all months |
| `variance` | `projected − greenlit` |
| `variancePct` | `variance / greenlit × 100` |
| `ledgerActuals` (footnote) | `Σ ledger[].totalBilled` |

**Important business semantic:** "Actuals to Date" means *forecasted live spend for past months*, not what's been invoiced. The footnote acknowledges this distinction by showing the ledger total separately.

### Endpoint

#### `GET /projects/:id/variance`

**Request**
```http
GET /projects/prj_2k9l/variance HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Optional query parameters**
- `asOf` — override "today" with a specific date

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "asOf": "2026-05-01",
  "timeline": {
    "elapsedMonths": 9,
    "totalMonths": 36,
    "remainingMonths": 27,
    "elapsedPct": 25.0
  },
  "summary": {
    "actualsToDate": 1842500,
    "remainingProjected": 8372500,
    "projectedTotal": 10215000,
    "greenlitTotal": 9750000,
    "variance": 465000,
    "variancePct": 4.77
  },
  "byGroup": [
    {
      "id": "devcosts",
      "name": "Development Costs",
      "color": "#6366f1",
      "actualsToDate": 1248000,
      "remainingProjected": 4992000,
      "projectedTotal": 6240000,
      "greenlitTotal": 6000000,
      "variance": 240000,
      "variancePct": 4.00,
      "sections": [
        {
          "id": "devfees",
          "title": "Developer Fees",
          "actualsToDate": 1102500,
          "remainingProjected": 3997500,
          "projectedTotal": 5100000,
          "greenlitTotal": 4900000,
          "variance": 200000,
          "variancePct": 4.08
        },
        {
          "id": "fictions",
          "title": "Paid by Fictions",
          "actualsToDate": 145500,
          "remainingProjected": 994500,
          "projectedTotal": 1140000,
          "greenlitTotal": 1100000,
          "variance": 40000,
          "variancePct": 3.64
        }
      ]
    },
    {
      "id": "porting",
      "name": "Porting Costs",
      "color": "#f59e0b",
      "actualsToDate": 0,
      "remainingProjected": 580000,
      "projectedTotal": 580000,
      "greenlitTotal": 600000,
      "variance": -20000,
      "variancePct": -3.33,
      "sections": [
        {
          "id": "porting_sec",
          "title": "Porting",
          "actualsToDate": 0,
          "remainingProjected": 580000,
          "projectedTotal": 580000,
          "greenlitTotal": 600000,
          "variance": -20000,
          "variancePct": -3.33
        }
      ]
    },
    {
      "id": "external",
      "name": "External Support Costs",
      "color": "#10b981",
      "actualsToDate": 594500,
      "remainingProjected": 800500,
      "projectedTotal": 1395000,
      "greenlitTotal": 1400000,
      "variance": -5000,
      "variancePct": -0.36,
      "sections": [
        {
          "id": "external_sec",
          "title": "External Support",
          "actualsToDate": 594500,
          "remainingProjected": 800500,
          "projectedTotal": 1395000,
          "greenlitTotal": 1400000,
          "variance": -5000,
          "variancePct": -0.36
        }
      ]
    }
  ],
  "ledgerCrossReference": {
    "ledgerActualsTotal": 1652340,
    "ledgerVsLiveActualsDiff": -190160,
    "note": "Ledger total differs from live actuals because the ledger reflects only invoiced amounts; live actuals include unbilled forecasted spend."
  }
}
```

### Permissions

| Endpoint | Required permission |
|---|---|
| `GET /variance` | studio member, project access |

---

## Cost Reports / Insights

In the prototype, `view === "reports"` auto-redirects to `view === "insights"` (line 667). Conceptually one page now.

### Editable Fields

**None.** Read-only.

The Export PDF button triggers `window.print()` — purely client-side.

### Calculated Fields

#### Budget Health Section

| Field | Formula |
|---|---|
| `elapsedMonths` | Count of `msLive` months ≤ today |
| `spentToDate` | `Σ ledger[].totalBilled` |
| `greenlitToDate` | `Σ grandTotal("greenlit", m.key)` for months `0..elapsedMonths−1` |
| `remainingLive` | `liveAll − spentToDate` |
| `burnRate` | `spentToDate / elapsedMonths` |
| `projectedTotal` | `burnRate × monthCount` |
| `estCompletion` | `ceil(remainingLive / burnRate)` if both > 0 |
| `pctComplete` | `(spentToDate / greenlitAll) × 100` |
| `pctElapsed` | `(elapsedMonths / monthCount) × 100` |
| `varianceToDate` | `spentToDate − greenlitToDate` |
| Health band | `pctComplete > 100` red; `> 80` yellow; else green |

#### Phase Spend Report

| Field | Formula |
|---|---|
| Per phase | `{name, color, monthCount, greenlit, live, diff, pctOfBudget}` |
| Phase status indicator | Inline progress bar tied to `pctOfBudget` |

#### Section Breakdown

| Field | Formula |
|---|---|
| Per section | `{group, section, live, greenlit, diff, pct}` |
| Filter | Only sections where `live > 0 OR greenlit > 0` |

#### Top Cost Items

| Field | Formula |
|---|---|
| `rowCosts[]` | Map every row to `{label, dept, live, greenlit}`, filter `live > 0`, sort descending |
| Top 10 | Slice of `rowCosts[0..10]` |
| Per-item variance | `live − greenlit` |

#### Charts

| Field | Formula |
|---|---|
| `monthlyActuals[]` | Per month: `{name, live, greenlit, elapsed}` |
| `burnData[]` | Per month: cumulative `{Actual, Greenlit, Projected}` |

#### Insights-specific

| Field | Formula |
|---|---|
| `groupSpends[]` | Per group: `{name, color, live, gl}` filtered to non-zero |
| `deptSpends{}` | `{dept: Σ row.live[m.key]}` aggregated by `meta.department \|\| meta.category` |
| `phaseSpends[]` | Per phase: `{name, months, live, gl}` filtered to non-zero |
| `overBudgetRows[]` | Top 5 rows where `liveTotal > greenlitTotal && greenlitTotal > 0` |

### Endpoint

#### `GET /projects/:id/insights`

**Request**
```http
GET /projects/prj_2k9l/insights?asOf=2026-05-01 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "asOf": "2026-05-01",
  "timeline": {
    "elapsedMonths": 9,
    "totalMonths": 36,
    "remainingMonths": 27,
    "pctElapsed": 25.0
  },
  "budgetHealth": {
    "totalBudget": 10215000,
    "greenlitTotal": 9750000,
    "spentToDate": 1652340,
    "greenlitToDate": 2437500,
    "remainingLive": 8562660,
    "burnRate": 183593,
    "projectedTotal": 6609333,
    "estCompletion": 47,
    "pctComplete": 16.95,
    "varianceToDate": -785160,
    "healthBand": "on_track",
    "isOverBudget": false,
    "isOverPacing": false
  },
  "byGroup": [
    {
      "id": "devcosts",
      "name": "Development Costs",
      "color": "#6366f1",
      "live": 6240000,
      "greenlit": 6000000,
      "pctOfTotal": 61.09
    },
    {
      "id": "porting",
      "name": "Porting Costs",
      "color": "#f59e0b",
      "live": 580000,
      "greenlit": 600000,
      "pctOfTotal": 5.68
    },
    {
      "id": "external",
      "name": "External Support Costs",
      "color": "#10b981",
      "live": 1395000,
      "greenlit": 1400000,
      "pctOfTotal": 13.66
    }
  ],
  "byPhase": [
    {
      "id": "concept",
      "name": "Concept",
      "color": "#818cf8",
      "monthCount": 3,
      "greenlit": 540000,
      "live": 562000,
      "diff": 22000,
      "diffPct": 4.07,
      "pctOfBudget": 5.50
    },
    {
      "id": "alpha",
      "name": "Alpha",
      "color": "#3730a3",
      "monthCount": 8,
      "greenlit": 2840000,
      "live": 3120000,
      "diff": 280000,
      "diffPct": 9.86,
      "pctOfBudget": 30.54
    }
  ],
  "byDepartment": [
    { "name": "Engineering", "spend": 2480000, "color": "#6366f1" },
    { "name": "Art", "spend": 1640000, "color": "#f43f5e" },
    { "name": "Design", "spend": 980000, "color": "#a855f7" }
  ],
  "bySection": [
    {
      "groupName": "Development Costs",
      "sectionName": "Developer Fees",
      "live": 5100000,
      "greenlit": 4900000,
      "diff": 200000,
      "pctVsGreenlit": 104.08
    }
  ],
  "topCostItems": [
    {
      "rowId": "row_n3kp",
      "label": "Lead Programmer",
      "dept": "Engineering",
      "live": 648000,
      "greenlit": 612000,
      "diff": 36000
    }
  ],
  "overBudgetRows": [
    {
      "rowId": "row_q4mr",
      "label": "UI Contractor",
      "dept": "Design",
      "live": 320000,
      "greenlit": 280000,
      "diff": 40000,
      "diffPct": 14.29
    }
  ],
  "charts": {
    "monthlyTrend": [
      { "month": "2025-08", "name": "Aug 25", "live": 180000, "greenlit": 180000, "elapsed": true }
    ],
    "cumulativeBurn": [
      { "month": "2025-08", "name": "Aug 25", "actual": 180000, "greenlit": 180000, "projected": 183593 }
    ]
  }
}
```

### Permissions

| Endpoint | Required permission |
|---|---|
| `GET /insights` | studio member, project access |

---

## Rollup

Two read-only summary tables: by **calendar year** and by **development phase**.

### Editable Fields

**None.** Pure aggregation view.

### Calculated Fields

#### Annual Rollup Table

| Field | Formula |
|---|---|
| `years[]` | `[...new Set(ms.map(m => m.year))]` |
| Subsection × year cell | `Σ rowsInSubsection.Σ live[m.key]` for months where `m.year === yr` |
| Section × year cell | `yearTotal("live", yr, sec.id)` |
| Group × year cell | `yearGroupTotal("live", yr, grp.id)` |
| Section row total | `Σ years.yearTotal("live", yr, sec.id)` |
| Group row total | `Σ years.yearGroupTotal("live", yr, grp.id)` |
| Grand total per year | `yearTotal("live", yr)` |
| Grand total | `liveAll` |

#### Phase Rollup Table

| Field | Formula |
|---|---|
| Subsection × phase cell | Filter months where `phaseAssignment[m.key] === pId`, then `Σ rowsInSubsection.Σ live[m.key]` |
| Section × phase cell | `phaseTotal("live", p.id, sec.id)` |
| Group × phase cell | `phaseGroupTotal("live", p.id, grp.id)` |
| Phase total (across all groups) | `phaseTotal("live", p.id)` |

Hierarchical structure: Group → Section → Subsection.

### Endpoint

#### `GET /projects/:id/rollup`

**Request**
```http
GET /projects/prj_2k9l/rollup?mode=live HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Optional query parameters**
- `mode` — `live` (default) or `greenlit`

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "mode": "live",
  "annual": {
    "years": [2025, 2026, 2027, 2028],
    "rows": [
      {
        "type": "group",
        "groupId": "devcosts",
        "name": "Development Costs",
        "color": "#6366f1",
        "values": { "2025": 1248000, "2026": 2496000, "2027": 1872000, "2028": 624000 },
        "total": 6240000,
        "children": [
          {
            "type": "section",
            "sectionId": "devfees",
            "name": "Developer Fees",
            "values": { "2025": 1020000, "2026": 2040000, "2027": 1530000, "2028": 510000 },
            "total": 5100000,
            "children": [
              {
                "type": "subsection",
                "subsectionId": "employees",
                "name": "Employees",
                "values": { "2025": 648000, "2026": 1296000, "2027": 972000, "2028": 324000 },
                "total": 3240000
              },
              {
                "type": "subsection",
                "subsectionId": "contractors_dev",
                "name": "Contractors",
                "values": { "2025": 372000, "2026": 744000, "2027": 558000, "2028": 186000 },
                "total": 1860000
              }
            ]
          }
        ]
      }
    ],
    "grandTotal": {
      "values": { "2025": 1923000, "2026": 4082500, "2027": 3035500, "2028": 1174000 },
      "total": 10215000
    }
  },
  "phase": {
    "phases": [
      { "id": "concept", "name": "Concept", "color": "#818cf8" },
      { "id": "prototype", "name": "Prototype", "color": "#6366f1" },
      { "id": "alpha", "name": "Alpha", "color": "#3730a3" }
    ],
    "rows": [
      {
        "type": "group",
        "groupId": "devcosts",
        "name": "Development Costs",
        "color": "#6366f1",
        "values": { "concept": 420000, "prototype": 720000, "alpha": 2400000 },
        "total": 6240000,
        "children": [
          {
            "type": "section",
            "sectionId": "devfees",
            "name": "Developer Fees",
            "values": { "concept": 350000, "prototype": 600000, "alpha": 2000000 },
            "total": 5100000
          }
        ]
      }
    ],
    "grandTotal": {
      "values": { "concept": 562000, "prototype": 945000, "alpha": 3120000 },
      "total": 10215000
    }
  }
}
```

### Permissions

| Endpoint | Required permission |
|---|---|
| `GET /rollup` | studio member, project access |

---

## Payment Schedule

Milestone-by-milestone payment ledger comparing greenlit vs live.

### Editable Fields

**None.** Read-only view.

### Calculated Fields

| Field | Formula |
|---|---|
| Per milestone | `{milestone: idx + 1, label: m.label, phase: phaseObj(phaseFor(m.key))}` |
| `g` (greenlit) | `effGrandTotal("greenlit", m.key)` (USD-aware via FX cascade) |
| `l` (live) | `effGrandTotal("live", m.key)` |
| `diff` | `l − g` |
| `cumDiff` | Running sum of `diff` from milestone 1 |

### Endpoint

#### `GET /projects/:id/payment-schedule`

**Request**
```http
GET /projects/prj_2k9l/payment-schedule HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Optional query parameters**
- `currency` — `usd` (default) or `native`

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "currency": "usd",
  "milestones": [
    {
      "milestone": 1,
      "monthKey": "2025-08",
      "label": "Aug 25",
      "phase": { "id": "concept", "name": "Concept", "color": "#818cf8" },
      "greenlit": 180000,
      "live": 180000,
      "diff": 0,
      "cumulativeDiff": 0
    },
    {
      "milestone": 2,
      "monthKey": "2025-09",
      "label": "Sep 25",
      "phase": { "id": "concept", "name": "Concept", "color": "#818cf8" },
      "greenlit": 180000,
      "live": 187000,
      "diff": 7000,
      "cumulativeDiff": 7000
    },
    {
      "milestone": 9,
      "monthKey": "2026-04",
      "label": "Apr 26",
      "phase": { "id": "prealpha", "name": "Pre-Alpha", "color": "#4338ca" },
      "greenlit": 285000,
      "live": 312000,
      "diff": 27000,
      "cumulativeDiff": 142000
    }
  ],
  "summary": {
    "totalGreenlit": 9750000,
    "totalLive": 10215000,
    "totalDiff": 465000,
    "milestonesOverBudget": 14,
    "milestonesUnderBudget": 8,
    "milestonesOnBudget": 14
  }
}
```

### Permissions

| Endpoint | Required permission |
|---|---|
| `GET /payment-schedule` | studio member, project access |

---

## Top Sheet

Master budget vs. ledger actuals, broken down by category group.

### Editable Fields

**None.** Read-only.

The page has sub-category drill-down, but those are UI-only states.

### Calculated Fields

#### Per Category Group

| Field | Formula |
|---|---|
| `groupEntries[]` | `ledger.filter(e => CAT_TO_GROUP[e.category] === cat.group)` |
| `groupSpent` | `Σ groupEntries.totalBilled` |
| `groupBudgeted` | Special-cased per group: Marketing → `Σ marketingBudget.categories[].budget`; Reserve/Contingency from `masterBudget`; Otherwise corresponding `masterBudget` field |
| `groupRemaining` | `budgeted − spent` |
| `groupUtilization` | `(spent / budgeted) × 100` |
| Color band | Green ≤ 80%, yellow ≤ 100%, red > 100% |

#### Per Sub-Category

| Field | Formula |
|---|---|
| `subEntries` | `groupEntries.filter(e => e.category === subKey \|\| CAT_TO_SUBGROUP[e.category] === subKey)` |
| `subSpent` | `Σ subEntries.totalBilled` |
| `subCount` | `subEntries.length` |
| `subBudgeted` | Marketing only: matching `marketingBudget.categories[].budget`. Otherwise 0. |
| `nestedItems[]` | For non-marketing groups: `cat.items[].sub` items |

#### Uncategorized

| Field | Formula |
|---|---|
| `categorized` | `Σ subs.spent` (excluding nested items) |
| `uncategorized` | `groupSpent − categorized` |

#### Total Row

| Field | Formula |
|---|---|
| `totalBudgeted` | `Σ topSheetData[].budgeted` |
| `totalSpent` | `Σ topSheetData[].spent` |
| `totalRemaining` | `totalBudgeted − totalSpent` |
| `totalUtilization` | `(totalSpent / totalBudgeted) × 100` |

### Endpoint

#### `GET /projects/:id/top-sheet`

**Request**
```http
GET /projects/prj_2k9l/top-sheet HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "totalBudgeted": 9750000,
    "totalSpent": 1652340,
    "totalRemaining": 8097660,
    "utilizationPct": 16.95
  },
  "groups": [
    {
      "groupName": "Development Costs",
      "budgeted": 6000000,
      "spent": 1248000,
      "remaining": 4752000,
      "utilizationPct": 20.80,
      "entryCount": 84,
      "healthBand": "on_track",
      "subs": [
        {
          "label": "Salaries",
          "budgeted": 0,
          "spent": 820000,
          "count": 42,
          "isNested": false,
          "nestedItems": [
            { "label": "Engineering", "budgeted": 0, "spent": 380000, "count": 18, "parentSub": "Salaries" },
            { "label": "Design", "budgeted": 0, "spent": 220000, "count": 12, "parentSub": "Salaries" },
            { "label": "Art", "budgeted": 0, "spent": 220000, "count": 12, "parentSub": "Salaries" }
          ]
        },
        {
          "label": "Contractors",
          "budgeted": 0,
          "spent": 320000,
          "count": 28,
          "isNested": false,
          "nestedItems": []
        }
      ],
      "uncategorized": 0
    },
    {
      "groupName": "External Support Costs",
      "budgeted": 1400000,
      "spent": 245340,
      "remaining": 1154660,
      "utilizationPct": 17.52,
      "entryCount": 18,
      "healthBand": "on_track",
      "subs": [
        { "label": "QA", "budgeted": 0, "spent": 142000, "count": 8 },
        { "label": "Localization", "budgeted": 0, "spent": 78000, "count": 6 },
        { "label": "Ratings", "budgeted": 0, "spent": 25340, "count": 4 }
      ],
      "uncategorized": 0
    },
    {
      "groupName": "Marketing Costs",
      "budgeted": 500000,
      "spent": 159000,
      "remaining": 341000,
      "utilizationPct": 31.80,
      "entryCount": 27,
      "healthBand": "on_track",
      "subs": [
        { "label": "Creative Materials", "budgeted": 100000, "spent": 48000, "count": 8 },
        { "label": "Promotional Materials", "budgeted": 75000, "spent": 22000, "count": 6 },
        { "label": "Media Spend", "budgeted": 200000, "spent": 84200, "count": 9 },
        { "label": "Marketing T&E", "budgeted": 50000, "spent": 4800, "count": 4 },
        { "label": "PR Expenses", "budgeted": 25000, "spent": 0, "count": 0 },
        { "label": "Events & Showcases", "budgeted": 30000, "spent": 0, "count": 0 },
        { "label": "Other Marketing", "budgeted": 20000, "spent": 0, "count": 0 }
      ],
      "uncategorized": 0
    },
    {
      "groupName": "Reserve",
      "budgeted": 250000,
      "spent": 0,
      "remaining": 250000,
      "utilizationPct": 0,
      "entryCount": 0,
      "healthBand": "on_track",
      "subs": [],
      "uncategorized": 0
    },
    {
      "groupName": "Contingency",
      "budgeted": 1000000,
      "spent": 0,
      "remaining": 1000000,
      "utilizationPct": 0,
      "entryCount": 0,
      "healthBand": "on_track",
      "subs": [],
      "uncategorized": 0
    }
  ]
}
```

### Permissions

| Endpoint | Required permission |
|---|---|
| `GET /top-sheet` | studio member, project access |

---

### Cross-Cutting Concerns for the Reporting Layer

#### 1. Caching Strategy

| Endpoint | Cache TTL | Invalidation |
|---|---|---|
| `GET /variance` | 5 minutes | On any cell write, ledger write, or amendment approval |
| `GET /insights` | 5 minutes | Same |
| `GET /rollup` | 10 minutes | On any cell write or phase change |
| `GET /payment-schedule` | 10 minutes | On any cell write or phase change |
| `GET /top-sheet` | 5 minutes | On any ledger write or master budget update |

Use ETags for conditional requests. Server returns `304 Not Modified` if unchanged.

#### 2. The `asOf` Parameter

Several endpoints accept `asOf=YYYY-MM-DD`:
- "Elapsed months" computed against `asOf` instead of today
- Ledger entries filtered to `invoiceDate <= asOf`
- Live and greenlit values are at **current state** (not snapshotted)

For full historical accuracy, pair `asOf` with a `snapshotId`.

#### 3. Currency Handling

- USD-only projects: all values in USD.
- Multi-currency projects: default response is USD-converted. Add `?currency=native` to get values in alt currency.

#### 4. PDF Export

Each reporting endpoint should have a PDF variant:
```
GET /projects/prj_2k9l/insights/export?format=pdf
GET /projects/prj_2k9l/variance/export?format=pdf
GET /projects/prj_2k9l/top-sheet/export?format=pdf
```

Returns `application/pdf` binary stream.

#### 5. Shared Aggregation Engine

All reporting endpoints reduce to the same primitives:
- `Σ row[mode][m.key]` filtered by various dimensions
- Counts of months by predicate
- FX-cascade USD conversions

**Recommendation:** build one server-side aggregation engine — `(projectId, dimensions, filters, mode)` → pivoted result. Every reporting endpoint becomes thin caller. Avoids math drift.

---


# Content & Metadata Pages

## Notes (Creative & Meeting)

Two views (`view === "notes_creative"` and `view === "notes_meeting"`) sharing one component branched by a `noteType` flag (line 8205). Identical UI; meeting notes additionally support transcript upload.

### Editable Fields

#### Per Note

| Field | Type | Default | Storage path |
|---|---|---|---|
| Title | Text | empty | `notesData[type][note].title` |
| Date | Date (YYYY-MM-DD) | today | `notesData[type][note].date` |
| Content | Multiline text (Markdown-friendly) | empty | `notesData[type][note].content` |
| Tags | Array of text | `[]` | `notesData[type][note].tags` |

#### Page-Level Actions

| Action | Effect |
|---|---|
| + New Note | Adds a blank note with today's date, opens in editor |
| Delete (per note) | Confirmation prompt, then removes |
| Open in editor | Selects note for full-pane editing |
| Upload Transcript (Meeting only) | File upload (`.txt`, `.vtt`, `.srt`); calls AI to summarize |

#### Transient State

| Field | Storage |
|---|---|
| Currently selected note | `noteEditing` (note ID) |
| Transcript processing flag | `transcriptProcessing` (UI-only) |

### Calculated Fields

| Field | Formula |
|---|---|
| `sorted[]` | `[...notes].sort((a, b) => (b.date \|\| "").localeCompare(a.date \|\| ""))` — newest first |
| Note count badge | `notes.length` |
| Per-note preview | `n.content?.slice(0, 60)` |
| `recentNotes[]` (for Home page) | `[...creative, ...meeting].sort by date.slice(0, 5)` |
| Editing state | Computed from URL/state |

The page does no derived math — notes are a leaf data structure.

### Endpoints

#### `GET /projects/:id/notes`

**Request**
```http
GET /projects/prj_2k9l/notes?type=meeting&limit=50 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Optional query parameters**
- `type` — `creative` / `meeting` / `all` (default `all`)
- `limit` — page size (default 100)
- `cursor` — pagination cursor
- `q` — free-text search across `title` and `content`
- `tag` — filter by tag

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "creativeCount": 14,
    "meetingCount": 32,
    "totalCount": 46
  },
  "notes": [
    {
      "id": "nte_a1b2",
      "type": "meeting",
      "date": "2026-04-30",
      "title": "Weekly producer sync — April 30",
      "content": "## Agenda\n- Alpha milestone status\n- Audio integration blockers\n- Marketing asset review\n\n## Decisions\n- Slip Alpha by 2 weeks; no scope changes\n- Approve external audio contractor for May–July\n\n## Action items\n- [ ] Pat: send updated alpha schedule\n- [ ] Sam: confirm audio contractor budget delta",
      "tags": ["weekly-sync", "alpha", "audio"],
      "createdAt": "2026-04-30T15:30:00Z",
      "createdBy": "Alex Chen",
      "updatedAt": "2026-04-30T16:15:00Z"
    },
    {
      "id": "nte_c3d4",
      "type": "creative",
      "date": "2026-04-22",
      "title": "Concept brief: Final boss arena",
      "content": "Visual reference: think arena gladiator combat with a cathedral aesthetic…",
      "tags": ["concept", "art-direction", "boss-design"],
      "createdAt": "2026-04-22T11:00:00Z",
      "createdBy": "Sam Park",
      "updatedAt": "2026-04-22T11:00:00Z"
    }
  ],
  "pagination": {
    "total": 32,
    "returned": 32,
    "nextCursor": null
  }
}
```

#### `POST /projects/:id/notes`

**Request**
```http
POST /projects/prj_2k9l/notes HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "type": "meeting",
  "title": "",
  "date": "2026-05-01",
  "content": "",
  "tags": []
}
```

**Response — 201 Created**
```json
{
  "id": "nte_e5f6",
  "type": "meeting",
  "date": "2026-05-01",
  "title": "",
  "content": "",
  "tags": [],
  "createdAt": "2026-05-01T22:00:00Z",
  "createdBy": "Alex Chen",
  "updatedAt": "2026-05-01T22:00:00Z",
  "auditEntryId": "aud_g7h8"
}
```

#### `PATCH /projects/:id/notes/:noteId`

**Request**
```http
PATCH /projects/prj_2k9l/notes/nte_e5f6 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "title": "Audio review with Devon",
  "content": "## Discussion\n- VO direction approach for Q2 sessions\n- Mastering pipeline for trailer cut\n\n## Decisions\n- Approve $4500 for VO direction\n- Studio time billed separately at $1700",
  "tags": ["audio", "review", "may-milestone"]
}
```

**Response — 200 OK**
```json
{
  "id": "nte_e5f6",
  "type": "meeting",
  "date": "2026-05-01",
  "title": "Audio review with Devon",
  "content": "## Discussion\n- VO direction approach…",
  "tags": ["audio", "review", "may-milestone"],
  "updatedAt": "2026-05-01T22:15:00Z",
  "auditEntryId": "aud_i9j0"
}
```

**Notes**
- Server-side debouncing: collapse rapid PATCHes within 5-second window into single audit entry.
- Tags are full-replacement.

#### `DELETE /projects/:id/notes/:noteId`

**Response — 200 OK**
```json
{
  "deletedNoteId": "nte_e5f6",
  "auditEntryId": "aud_k1l2"
}
```

#### `POST /projects/:id/notes/transcript`

**Request**
```http
POST /projects/prj_2k9l/notes/transcript HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(file as multipart field "file"; optional "meetingDate" text field)
```

**Response — 200 OK**
```json
{
  "transcriptId": "trn_m3n4",
  "fileName": "weekly-sync-april-30.vtt",
  "fileSize": 142800,
  "extractedNote": {
    "title": "Weekly producer sync — April 30",
    "date": "2026-04-30",
    "content": "## Attendees\n- Alex Chen, Sam Park, Pat Singh, Jamie Rivera\n\n## Agenda\n- Alpha milestone status\n- Audio integration blockers\n- Marketing asset review\n\n## Decisions\n- Slip Alpha by 2 weeks; no scope changes\n- Approve external audio contractor for May–July\n\n## Action items\n- [ ] Pat: send updated alpha schedule\n- [ ] Sam: confirm audio contractor budget delta\n- [ ] Jamie: prepare audio contractor onboarding",
    "tags": ["weekly-sync", "alpha", "audio"]
  },
  "confidence": "high",
  "transcriptUrl": "/projects/prj_2k9l/notes/transcript/trn_m3n4/raw"
}
```

**Notes**
- File stored server-side (S3).
- AI extraction synchronous for files under ~5 MB.
- Allowed types: `.txt`, `.vtt`, `.srt`.
- Rate-limited per project (suggest 20/day).

#### `POST /projects/:id/notes/transcript/:transcriptId/commit`

**Request**
```http
POST /projects/prj_2k9l/notes/transcript/trn_m3n4/commit HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "title": "Weekly producer sync — April 30",
  "date": "2026-04-30",
  "content": "## Attendees\n- Alex Chen…",
  "tags": ["weekly-sync", "alpha"],
  "attachTranscript": true
}
```

**Response — 201 Created**
```json
{
  "id": "nte_o5p6",
  "type": "meeting",
  "date": "2026-04-30",
  "title": "Weekly producer sync — April 30",
  "content": "## Attendees…",
  "tags": ["weekly-sync", "alpha"],
  "transcriptUrl": "/projects/prj_2k9l/notes/nte_o5p6/transcript",
  "createdAt": "2026-05-01T22:30:00Z",
  "createdBy": "Alex Chen",
  "auditEntryId": "aud_q7r8"
}
```

### Permissions Summary (Notes)

| Endpoint | Required permission |
|---|---|
| `GET /notes` | studio member, project access |
| `POST /notes` | `editNotes` |
| `PATCH /notes/:id` | `editNotes` |
| `DELETE /notes/:id` | `editNotes` |
| `POST /notes/transcript` | `editNotes` (rate-limited) |
| `POST /notes/transcript/:id/commit` | `editNotes` |

---

## Documents

Project file library. The AI assistant can reference documents when "Docs On" is toggled.

### Editable Fields

| Field | Type | Storage path |
|---|---|---|
| File upload | PDF / image / text / Word | `projectDocs[].data` (base64 in prototype, S3 in production) |

#### Page-Level Actions

| Action | Effect |
|---|---|
| Upload file | Stores doc; checks 4 MB cap (client-side); writes to `projectDocs[]` |
| Download (per doc) | Triggers browser download |
| Delete (per doc) | Removes from `projectDocs[]` |

There are **no editable metadata fields** on uploaded documents in the prototype.

### Calculated Fields

| Field | Formula |
|---|---|
| `formatSize(bytes)` | `bytes > 1MB ? "{X.X} MB" : "{X} KB"` |
| `typeIcon(type)` | `pdf → 📄`, `image → 🖼️`, `text → 📝`, `word → 📃`, else `📎` |
| File count | `projectDocs.length` |
| Total storage used | `Σ projectDocs[].size` |

### Endpoints

#### `GET /projects/:id/documents`

**Request**
```http
GET /projects/prj_2k9l/documents HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Optional query parameters**
- `type` — filter by MIME type prefix
- `q` — free-text search on filename
- `limit`, `cursor` — pagination

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "documentCount": 8,
    "totalBytes": 12480200,
    "totalSizeFormatted": "11.9 MB"
  },
  "documents": [
    {
      "id": "doc_a1b2",
      "name": "Publishing_Agreement_v3_signed.pdf",
      "type": "application/pdf",
      "size": 2480200,
      "sizeFormatted": "2.4 MB",
      "downloadUrl": "/projects/prj_2k9l/documents/doc_a1b2/file",
      "uploadedAt": "2026-02-14T15:00:00Z",
      "uploadedBy": "Alex Chen"
    },
    {
      "id": "doc_c3d4",
      "name": "Concept_Art_Pack_April.zip",
      "type": "application/zip",
      "size": 8240000,
      "sizeFormatted": "7.9 MB",
      "downloadUrl": "/projects/prj_2k9l/documents/doc_c3d4/file",
      "uploadedAt": "2026-04-15T10:00:00Z",
      "uploadedBy": "Sam Park"
    }
  ],
  "pagination": {
    "total": 8,
    "returned": 8,
    "nextCursor": null
  }
}
```

#### `POST /projects/:id/documents`

**Request**
```http
POST /projects/prj_2k9l/documents HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(file as multipart field "file")
```

**Response — 201 Created**
```json
{
  "id": "doc_g7h8",
  "name": "Publishing_Agreement_v4_redlines.pdf",
  "type": "application/pdf",
  "size": 1240000,
  "sizeFormatted": "1.2 MB",
  "downloadUrl": "/projects/prj_2k9l/documents/doc_g7h8/file",
  "uploadedAt": "2026-05-01T22:45:00Z",
  "uploadedBy": "Alex Chen",
  "auditEntryId": "aud_i9j0"
}
```

**Notes**
- File size cap: prototype 4 MB; production should raise to **at least 25 MB**.
- Allowed types: PDF, PNG, JPG, WEBP, GIF, TXT, MD, DOC, DOCX, XLS, XLSX, ZIP.
- Server-side MIME sniffing should verify.
- Stored in S3: `projects/<projectId>/documents/<docId>/<filename>`.

#### `GET /projects/:id/documents/:docId/file`

Returns binary stream with appropriate `Content-Type` and `Content-Disposition`.

#### `DELETE /projects/:id/documents/:docId`

**Response — 200 OK**
```json
{
  "deletedDocumentId": "doc_g7h8",
  "auditEntryId": "aud_k1l2"
}
```

#### `POST /projects/:id/documents/:docId/extract-text`

Extract text content from document for AI context.

**Request**
```http
POST /projects/prj_2k9l/documents/doc_a1b2/extract-text HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "documentId": "doc_a1b2",
  "extractedAt": "2026-05-01T23:00:00Z",
  "characterCount": 84200,
  "tokenCount": 21050,
  "preview": "PUBLISHING AGREEMENT — between Fictions ('Publisher') and External Studio Ltd ('Developer')…"
}
```

**Notes**
- Server caches extracted text. Subsequent AI queries use cached extraction.
- For very large docs, extraction may chunk and AI uses retrieval.

### Permissions Summary (Documents)

| Endpoint | Required permission |
|---|---|
| `GET /documents` | studio member, project access |
| `POST /documents` | `editNotes` |
| `GET /documents/:id/file` | studio member, project access |
| `DELETE /documents/:id` | `editNotes` |
| `POST /documents/:id/extract-text` | studio member, project access |

---

## Milestones

One row per month of the live timeline (months ↔ milestones are 1:1). Each milestone has free-form notes plus auto-derived budget metrics.

### Editable Fields

#### Per Milestone

| Field | Type | Default | Storage path |
|---|---|---|---|
| Build Information | Multiline text | empty | `milestoneData[monthKey].buildInfo` |
| Milestone Notes | Multiline text | empty | `milestoneData[monthKey].notes` |
| Dropbox Folder URL | URL | empty | `milestoneData[monthKey].dropboxFolder` |

#### Transient State

| Field | Storage |
|---|---|
| Expanded panel | `milestoneData[monthKey]._expanded` (UI-only) |

### Calculated Fields

| Field | Formula |
|---|---|
| Milestone number | `idx + 1` (1-based) |
| Phase | `project.phaseAssignment[m.key]` → `project.phases.find(id).name` and `.color` |
| `monthBurn` | `effGrandTotal("live", m.key)` — current month's spend |
| `ltdSpend` | `Σ effGrandTotal("live", mm.key)` for months `0..idx` (life-to-date spend) |
| `totalBudget` | `Σ effGrandTotal("live", m.key)` over `msLive` |
| `remainingBudget` | `totalBudget − ltdSpend` |
| Progress bar percentage | `min(100, ltdSpend / totalBudget × 100)` |
| Pct of total | `(ltdSpend / totalBudget × 100).toFixed(1)` |

The page is purely a budget rollup with editable note fields layered on top.

### Endpoints

#### `GET /projects/:id/milestones`

**Request**
```http
GET /projects/prj_2k9l/milestones HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "totalMilestones": 36,
    "totalBudget": 10215000,
    "elapsedMilestones": 9,
    "milestonesWithNotes": 7
  },
  "milestones": [
    {
      "milestoneNumber": 1,
      "monthKey": "2025-08",
      "label": "Aug 25",
      "phase": {
        "id": "concept",
        "name": "Concept",
        "color": "#818cf8"
      },
      "monthBurn": 180000,
      "ltdSpend": 180000,
      "ltdSpendPct": 1.76,
      "remainingBudget": 10035000,
      "isElapsed": true,
      "buildInfo": "v0.1.0 — kickoff build, story bible draft 1",
      "notes": "Project kickoff. Team onboarded; Confluence space created.",
      "dropboxFolder": "https://dropbox.com/scl/fo/abc123/concept-month-1",
      "updatedAt": "2025-09-02T10:00:00Z"
    },
    {
      "milestoneNumber": 9,
      "monthKey": "2026-04",
      "label": "Apr 26",
      "phase": {
        "id": "prealpha",
        "name": "Pre-Alpha",
        "color": "#4338ca"
      },
      "monthBurn": 312000,
      "ltdSpend": 1842500,
      "ltdSpendPct": 18.04,
      "remainingBudget": 8372500,
      "isElapsed": true,
      "buildInfo": "Pre-Alpha build 0.7.3 — all systems online; balancing pass in progress",
      "notes": "Audio integration delayed by 2 weeks. Marketing asset pipeline up and running.",
      "dropboxFolder": "https://dropbox.com/scl/fo/xyz789/prealpha-april",
      "updatedAt": "2026-04-30T18:00:00Z"
    },
    {
      "milestoneNumber": 10,
      "monthKey": "2026-05",
      "label": "May 26",
      "phase": {
        "id": "prealpha",
        "name": "Pre-Alpha",
        "color": "#4338ca"
      },
      "monthBurn": 285000,
      "ltdSpend": 2127500,
      "ltdSpendPct": 20.83,
      "remainingBudget": 8087500,
      "isElapsed": false,
      "buildInfo": "",
      "notes": "",
      "dropboxFolder": "",
      "updatedAt": null
    }
  ]
}
```

#### `PATCH /projects/:id/milestones/:monthKey`

**Request**
```http
PATCH /projects/prj_2k9l/milestones/2026-05 HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "buildInfo": "Pre-Alpha build 0.8.0 target — combat polish + audio integration",
  "notes": "Critical milestone — first showable to publishing partner.",
  "dropboxFolder": "https://dropbox.com/scl/fo/m5n6/prealpha-may"
}
```

**Response — 200 OK**
```json
{
  "monthKey": "2026-05",
  "milestoneNumber": 10,
  "buildInfo": "Pre-Alpha build 0.8.0 target — combat polish + audio integration",
  "notes": "Critical milestone — first showable to publishing partner.",
  "dropboxFolder": "https://dropbox.com/scl/fo/m5n6/prealpha-may",
  "updatedAt": "2026-05-01T23:15:00Z",
  "updatedBy": "Alex Chen",
  "auditEntryId": "aud_m3n4"
}
```

**Notes**
- All three fields optional in body; partial-merge.
- Endpoint creates `milestoneData[monthKey]` entry if it doesn't exist.

#### `DELETE /projects/:id/milestones/:monthKey`

Clear all metadata for a milestone (keeps the milestone — that's just a month).

**Response — 200 OK**
```json
{
  "monthKey": "2026-05",
  "cleared": true,
  "auditEntryId": "aud_o5p6"
}
```

### Permissions Summary (Milestones)

| Endpoint | Required permission |
|---|---|
| `GET /milestones` | studio member, project access |
| `PATCH /milestones/:monthKey` | `editNotes` OR `editBudget` |
| `DELETE /milestones/:monthKey` | `editNotes` |

---

## History & Audit

Two stacked features behind one tab: **Snapshots** (point-in-time backups with restore) and **Audit Log** (chronological record of every action).

### Editable Fields

The page itself has no editable user-input fields.

| Field | Type | Storage |
|---|---|---|
| Audit log filter | Text | `auditFilter` (UI state, transient) |
| Currently expanded audit row | ID | `expandedAudit` (UI state, transient) |

#### Page-Level Actions

| Action | Effect |
|---|---|
| Save Snapshot Now | Creates manual snapshot tagged "Manual snapshot" |
| Restore (per snapshot) | Confirms, saves "Pre-restore backup" snapshot, then restores |
| Tab toggle | Snapshots / Audit Log |
| Filter audit | Free-text filter across action, detail, user fields |

### Calculated Fields

#### Snapshots Tab

| Field | Formula |
|---|---|
| `history[]` | `[...changeHistory].reverse()` (newest first) |
| Per-snapshot diff vs current | `compareSnap(snap)` returns `{rowDiff, liveDiff, ledgerDiff}` |
| `rowDiff` | `currentRowCount − snapshotRowCount` |
| `liveDiff` | `currentLiveTotal − snapshotLiveTotal` |
| `ledgerDiff` | `currentLedgerCount − snapshotLedgerCount` |
| "LATEST" badge | First entry only |
| "Restore" pill | Color-coded based on `entry.action` |

#### Audit Log Tab

| Field | Formula |
|---|---|
| `logs[]` | `[...auditLog].reverse()` (newest first) |
| `filtered[]` | If `auditFilter` non-empty: `logs.filter(l => action.includes(filter) \|\| detail.includes(filter) \|\| user.includes(filter))` |
| Action chip color | Lookup map: "Edit cell" → dim, "Add row" → green, "Delete row" → red, etc. |
| User initial badge | `l.user?.[0]?.toUpperCase()` |
| Display cap | `filtered.slice(0, 100)` — only first 100 rendered |
| `hasMore` indicator | If `filtered.length > 100` |

### Endpoints

#### `GET /projects/:id/history/snapshots`

**Request**
```http
GET /projects/prj_2k9l/history/snapshots?limit=20 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "totalSnapshots": 24,
    "oldestAt": "2025-08-12T14:22:00Z",
    "newestAt": "2026-05-01T17:00:00Z"
  },
  "snapshots": [
    {
      "id": "snap_a1b2",
      "action": "Manual snapshot",
      "date": "2026-05-01T17:00:00Z",
      "user": "Alex Chen",
      "userRole": "admin",
      "isLatest": true,
      "isRestore": false,
      "stats": {
        "rowCount": 87,
        "liveTotal": 10215000,
        "ledgerEntryCount": 142,
        "greenlitVersion": 3
      },
      "diffVsCurrent": {
        "rowDiff": 0,
        "liveDiff": 0,
        "ledgerDiff": 0
      }
    },
    {
      "id": "snap_c3d4",
      "action": "Save greenlight v3",
      "date": "2026-02-14T15:00:00Z",
      "user": "Sam Park",
      "userRole": "finance",
      "isLatest": false,
      "isRestore": false,
      "stats": {
        "rowCount": 84,
        "liveTotal": 9450000,
        "ledgerEntryCount": 98,
        "greenlitVersion": 2
      },
      "diffVsCurrent": {
        "rowDiff": 3,
        "liveDiff": 765000,
        "ledgerDiff": 44
      }
    }
  ]
}
```

#### `POST /projects/:id/history/snapshots`

**Request**
```http
POST /projects/prj_2k9l/history/snapshots HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "label": "Pre-publisher review snapshot"
}
```

**Response — 201 Created**
```json
{
  "id": "snap_g7h8",
  "action": "Pre-publisher review snapshot",
  "date": "2026-05-01T23:30:00Z",
  "user": "Alex Chen",
  "userRole": "admin",
  "stats": {
    "rowCount": 87,
    "liveTotal": 10215000,
    "ledgerEntryCount": 142,
    "greenlitVersion": 3
  },
  "auditEntryId": "aud_q7r8"
}
```

**Notes**
- Server snapshots entire project state into a single immutable record.
- Store in compressed form, ideally object storage (S3) referenced by the database row.

#### `GET /projects/:id/history/snapshots/:snapshotId`

**Request**
```http
GET /projects/prj_2k9l/history/snapshots/snap_a1b2 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "id": "snap_a1b2",
  "action": "Manual snapshot",
  "date": "2026-05-01T17:00:00Z",
  "user": "Alex Chen",
  "snapshot": {
    "rows": [],
    "ledger": [],
    "masterBudget": { "developmentCosts": 6500000 },
    "marketingBudget": {},
    "phases": [],
    "phaseAssignment": {},
    "glPhases": [],
    "glPnl": {},
    "glOneSheet": {},
    "milestoneData": {},
    "closedMonths": {},
    "greenlitVersion": 3,
    "greenlitDate": "2026-02-14"
  },
  "size": 248320
}
```

#### `POST /projects/:id/history/snapshots/:snapshotId/restore`

**Most destructive operation in the entire app.**

**Request**
```http
POST /projects/prj_2k9l/history/snapshots/snap_c3d4/restore HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "confirmRestore": true,
  "note": "Reverting to GL v2 state to investigate variance discrepancy."
}
```

**Response — 200 OK**
```json
{
  "restoredFromSnapshotId": "snap_c3d4",
  "preRestoreBackupSnapshotId": "snap_i9j0",
  "restoredAt": "2026-05-01T23:45:00Z",
  "restoredBy": "Alex Chen",
  "auditEntryId": "aud_s9t0",
  "project": {
    "rowCount": 84,
    "liveTotal": 9450000,
    "ledgerEntryCount": 98,
    "greenlitVersion": 2
  }
}
```

**Notes**
- Require `confirmRestore: true` in body as safeguard.
- Permission: `manageUsers` or admin.
- After restore, all open WebSocket connections sent `project.restored` event.
- **Auto-creates "Pre-restore backup" snapshot first.**

#### `DELETE /projects/:id/history/snapshots/:snapshotId`

**Response — 200 OK**
```json
{
  "deletedSnapshotId": "snap_e5f6",
  "auditEntryId": "aud_u1v2"
}
```

**Notes**
- Cannot delete most recent snapshot or any referenced by approved amendment.
- Permission: admin only.

#### `GET /projects/:id/history/audit`

**Request**
```http
GET /projects/prj_2k9l/history/audit?q=ledger&user=Alex&from=2026-04-01&limit=100 HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Optional query parameters**
- `q` — free-text filter
- `user` — exact user filter
- `action` — exact action filter
- `actionType` — category filter: `cell_edit`, `row_change`, `ledger`, `amendment`, `greenlight`, `recon`, `import`
- `from` / `to` — date range
- `limit` — page size (default 100)
- `cursor` — pagination cursor

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "totalEntries": 4280,
    "filteredCount": 87,
    "oldestAt": "2025-08-12T14:22:00Z",
    "newestAt": "2026-05-01T23:45:00Z"
  },
  "entries": [
    {
      "id": "aud_a1b2",
      "date": "2026-05-01T15:00:00Z",
      "user": "Alex Chen",
      "userRole": "admin",
      "action": "Edit cell",
      "actionType": "cell_edit",
      "detail": "Lead Programmer - Pat Singh, May 2026",
      "extra": {
        "rowId": "row_n3kp",
        "rowName": "Lead Programmer",
        "dept": "Engineering",
        "mode": "live",
        "mKey": "2026-05",
        "oldVal": 18500,
        "newVal": 19000
      }
    },
    {
      "id": "aud_c3d4",
      "date": "2026-05-01T13:00:00Z",
      "user": "Sam Park",
      "userRole": "finance",
      "action": "Approve amendment",
      "actionType": "amendment",
      "detail": "Amendment 3 to GL v3 — External Support contractor rates increased",
      "extra": {
        "amendmentId": "amd_e7f8",
        "previousVersion": 3,
        "newVersion": 4,
        "delta": 350000
      }
    }
  ],
  "pagination": {
    "total": 87,
    "returned": 87,
    "nextCursor": null
  }
}
```

#### `GET /projects/:id/history/audit/:entryId`

**Response — 200 OK**
```json
{
  "id": "aud_a1b2",
  "date": "2026-05-01T15:00:00Z",
  "user": "Alex Chen",
  "userRole": "admin",
  "userIp": "203.0.113.42",
  "userAgent": "Mozilla/5.0 …",
  "action": "Edit cell",
  "actionType": "cell_edit",
  "detail": "Lead Programmer - Pat Singh, May 2026",
  "extra": {
    "rowId": "row_n3kp",
    "rowName": "Lead Programmer",
    "dept": "Engineering",
    "mode": "live",
    "mKey": "2026-05",
    "oldVal": 18500,
    "newVal": 19000,
    "delta": 500
  },
  "relatedEntries": [
    { "id": "aud_a1b3", "action": "Edit cell", "date": "2026-05-01T15:00:01Z" },
    { "id": "aud_a1b4", "action": "Edit cell", "date": "2026-05-01T15:00:02Z" }
  ]
}
```

#### `POST /projects/:id/history/audit/export`

**Request**
```http
POST /projects/prj_2k9l/history/audit/export HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "format": "csv",
  "from": "2026-01-01",
  "to": "2026-04-30",
  "actionTypes": ["amendment", "greenlight", "ledger"]
}
```

Returns binary stream (`text/csv` or `application/json`) with `Content-Disposition: attachment`.

**Notes**
- Permission: admin or finance only.
- Large date ranges may return `202 Accepted` and asynchronously prepare the file.

### Permissions Summary (History & Audit)

| Endpoint | Required permission |
|---|---|
| `GET /history/snapshots` | studio member, project access |
| `POST /history/snapshots` | `editSettings` |
| `GET /history/snapshots/:id` | studio member, project access |
| `POST /history/snapshots/:id/restore` | `manageUsers` or admin |
| `DELETE /history/snapshots/:id` | admin only |
| `GET /history/audit` | studio member, project access |
| `GET /history/audit/:id` | studio member, project access |
| `POST /history/audit/export` | admin or finance |

---


# Developer Portal

A separate authentication context for **external developers** — third-party studios that the publisher (Fictions) is funding. They get scoped access to a single project: read-only budget visibility, ability to submit budget changes for approval, and ability to upload invoices to the queue.

**Critical isolation requirement:** the dev portal must run on a separate subdomain (`portal.fictions-folio.com` vs `app.fictions-folio.com`) with its own session cookie. This prevents external developers from ever sharing context with internal Fictions staff.

### Auth Model

External developers do not appear in `studio.users[]`. Instead:

1. A producer issues a **portal invitation** scoped to one project.
2. Invitation generates a unique URL with a token, emailed to the developer.
3. Developer clicks the link, sets a password, and is authenticated against `portal_sessions`, not `studio_sessions`.
4. Their identity has no `studioId` — only a `projectId` they're permitted to view.

### Editable Fields

#### From Producer's Side

| Field | Type | Storage |
|---|---|---|
| Developer email | Email | `portalInvitations[].email` |
| Developer name | Text | `portalInvitations[].name` |
| Project access | Single project ID | `portalInvitations[].projectId` |
| Permissions overlay | Multi-select from `{viewBudget, viewMilestones, submitBudgetChanges, submitInvoices, viewGreenlit, viewLive}` | `portalInvitations[].permissions` |
| Invitation expiration | Date | `portalInvitations[].expiresAt` |

#### From Developer's Side (in the portal)

| Field | Type | Storage path |
|---|---|---|
| Account password | Password | `portal_users.password_hash` |
| Profile name | Text | `portal_users.name` |
| Submitted budget change note | Multiline text | `changeLog[batchId].note` |
| Submitted budget change cells | Cell edits | `changeLog[batchId].changes[]` |
| Submitted invoice file | File | `invoiceQueue[].fileData` |
| Submitted invoice note | Text | `invoiceQueue[].note` |

### Calculated Fields

#### From Producer's View (managing portal invitations)

| Field | Formula |
|---|---|
| Pending invitations count | `Σ portalInvitations[].filter(i => i.status === "pending")` |
| Active developers count | `Σ portalInvitations[].filter(i => i.status === "accepted" && !revoked)` |
| Per-invitation status | `pending` / `accepted` / `expired` / `revoked` |
| Days until expiration | `(expiresAt - now) / (1000*60*60*24)` rounded down |

#### From Developer's View

| Field | Formula |
|---|---|
| Visible budget rows | All `project.rows[]`, but `live`/`greenlit` filtered by permissions |
| Submission history | `changeLog[].filter(c => c.submittedBy === devName)` |
| Submission status | `pending` / `approved` / `rejected` |
| Invoice history | `invoiceQueue[].filter(q => q.submittedBy === devName)` |

### Endpoints — Producer Side (Studio API)

#### `POST /studios/:id/portal-invitations`

**Request**
```http
POST /studios/std_a8f3/portal-invitations HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "email": "lead@external-studio.com",
  "name": "Riley Chen",
  "projectId": "prj_2k9l",
  "permissions": ["viewBudget", "viewMilestones", "submitBudgetChanges", "submitInvoices"],
  "expiresAt": "2026-08-01"
}
```

**Response — 201 Created**
```json
{
  "id": "inv_a1b2",
  "email": "lead@external-studio.com",
  "name": "Riley Chen",
  "projectId": "prj_2k9l",
  "projectName": "Covenant",
  "permissions": ["viewBudget", "viewMilestones", "submitBudgetChanges", "submitInvoices"],
  "status": "pending",
  "expiresAt": "2026-08-01T00:00:00Z",
  "invitationUrl": "https://portal.fictions-folio.com/accept?token=eyJ...",
  "tokenExpiresAt": "2026-05-08T00:00:00Z",
  "createdBy": "Alex Chen",
  "createdAt": "2026-05-01T23:50:00Z",
  "auditEntryId": "aud_c3d4"
}
```

**Notes**
- Token is single-use and short-lived (7 days default).
- After acceptance, a long-lived `portal_users` record is created.
- Invitation email queued via SES/SendGrid.

#### `GET /studios/:id/portal-invitations`

**Request**
```http
GET /studios/std_a8f3/portal-invitations?projectId=prj_2k9l HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "studioId": "std_a8f3",
  "summary": {
    "pending": 1,
    "accepted": 2,
    "revoked": 0,
    "expired": 0
  },
  "invitations": [
    {
      "id": "inv_a1b2",
      "email": "lead@external-studio.com",
      "name": "Riley Chen",
      "projectId": "prj_2k9l",
      "projectName": "Covenant",
      "permissions": ["viewBudget", "viewMilestones", "submitBudgetChanges", "submitInvoices"],
      "status": "accepted",
      "acceptedAt": "2026-05-02T10:30:00Z",
      "lastLoginAt": "2026-05-02T14:22:00Z",
      "expiresAt": "2026-08-01T00:00:00Z",
      "createdAt": "2026-05-01T23:50:00Z",
      "createdBy": "Alex Chen"
    }
  ]
}
```

#### `DELETE /studios/:id/portal-invitations/:invitationId`

Revokes invitation; if accepted, terminates portal user's session.

**Response — 200 OK**
```json
{
  "revokedInvitationId": "inv_a1b2",
  "revokedAt": "2026-05-03T09:00:00Z",
  "sessionsTerminated": 1,
  "auditEntryId": "aud_e5f6"
}
```

### Endpoints — Developer Side (Portal API)

These run on a separate API subdomain: `https://portal-api.fictions-folio.com`.

#### `POST /portal/sessions`

**Request — accept invitation**
```http
POST /portal/sessions HTTP/1.1
Content-Type: application/json

{
  "action": "accept_invitation",
  "token": "eyJhbGciOiJIUzI1NiJ9...",
  "password": "secure-password-here",
  "name": "Riley Chen"
}
```

**Response — 201 Created**
```json
{
  "userId": "pu_g7h8",
  "name": "Riley Chen",
  "email": "lead@external-studio.com",
  "session": {
    "token": "portal_sess_eyJ...",
    "expiresAt": "2026-05-09T10:30:00Z"
  },
  "projectAccess": [
    {
      "projectId": "prj_2k9l",
      "projectName": "Covenant",
      "permissions": ["viewBudget", "viewMilestones", "submitBudgetChanges", "submitInvoices"]
    }
  ]
}
```

**Request — sign in (existing portal user)**
```http
POST /portal/sessions HTTP/1.1
Content-Type: application/json

{
  "action": "sign_in",
  "email": "lead@external-studio.com",
  "password": "secure-password-here"
}
```

#### `GET /portal/projects/:id/budget`

Read-only budget access scoped to permissions.

**Request**
```http
GET /portal/projects/prj_2k9l/budget HTTP/1.1
Authorization: Bearer portal_sess_eyJ...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "projectName": "Covenant",
  "permissionsApplied": ["viewBudget", "viewMilestones", "submitBudgetChanges"],
  "startDate": "2025-08",
  "monthCount": 36,
  "rows": [
    {
      "id": "row_n3kp",
      "sectionName": "Developer Fees",
      "subsectionName": "Employees",
      "meta": { "role": "Lead Programmer", "department": "Engineering", "name": "Pat Singh" },
      "live": { "2025-08": 18000, "2025-09": 18000 },
      "greenlit": null
    }
  ],
  "totals": {
    "live": { "grandTotal": 8215000 },
    "greenlit": null
  }
}
```

**Notes**
- `greenlit` returned only if `viewGreenlit` permission granted.
- `live` returned only if `viewLive` or `viewBudget` granted.
- No FX cascade complexity exposed — backend pre-computes USD values.

#### `POST /portal/projects/:id/budget/changes`

Developer queues a batch of cell-level edits for producer review.

**Request**
```http
POST /portal/projects/prj_2k9l/budget/changes HTTP/1.1
Authorization: Bearer portal_sess_eyJ...
Content-Type: application/json

{
  "note": "Need to bring on a contract animator for 3 months to hit Alpha. Existing contractor budget can absorb $24k; we need an additional $12k.",
  "changes": [
    { "rowId": "row_q4mr", "monthKey": "2026-05", "newValue": 12000 },
    { "rowId": "row_q4mr", "monthKey": "2026-06", "newValue": 12000 },
    { "rowId": "row_q4mr", "monthKey": "2026-07", "newValue": 12000 }
  ]
}
```

**Response — 201 Created**
```json
{
  "batchId": "bch_x7p2",
  "status": "pending",
  "submittedBy": "Riley Chen",
  "submittedAt": "2026-05-02T13:45:00Z",
  "source": "dev-portal",
  "note": "Need to bring on a contract animator for 3 months to hit Alpha…",
  "changes": [
    { "rowId": "row_q4mr", "rowName": "UI Contractor — External Studio Ltd", "monthKey": "2026-05", "oldValue": 0, "newValue": 12000 },
    { "rowId": "row_q4mr", "rowName": "UI Contractor — External Studio Ltd", "monthKey": "2026-06", "oldValue": 0, "newValue": 12000 },
    { "rowId": "row_q4mr", "rowName": "UI Contractor — External Studio Ltd", "monthKey": "2026-07", "oldValue": 0, "newValue": 12000 }
  ]
}
```

**Critical: writes go to a CHANGE QUEUE, not directly to project state.**

This is the key divergence from the prototype's behavior. In the prototype (line 11705), the dev portal can write rows directly to project state. **In production, ALL portal writes must funnel through the approval queue.** A producer with `approveBudgetChanges` permission must approve the batch before any row values are mutated.

**Notes**
- Permission required: `submitBudgetChanges`
- Notification fired to users with `approveBudgetChanges`
- Surfaces on Amendments page in the Budget Change Reviews queue
- Developer cannot delete or modify after submission

#### `POST /portal/projects/:id/budget/rows`

Developer proposes a new row.

**Request**
```http
POST /portal/projects/prj_2k9l/budget/rows HTTP/1.1
Authorization: Bearer portal_sess_eyJ...
Content-Type: application/json

{
  "sectionId": "devfees",
  "subsectionId": "contractors_dev",
  "meta": {
    "role": "Contract Animator",
    "department": "Animation",
    "name": "TBD"
  },
  "proposedCells": {
    "2026-05": 12000,
    "2026-06": 12000,
    "2026-07": 12000
  },
  "note": "New animator for Alpha milestone push."
}
```

**Response — 201 Created**
```json
{
  "proposalId": "prop_y9z0",
  "status": "pending",
  "submittedBy": "Riley Chen",
  "submittedAt": "2026-05-02T13:50:00Z"
}
```

**Notes**
- Producer must approve before row appears in grid.
- Same approval queue as cell-level changes.

#### `POST /portal/projects/:id/invoices`

**Request**
```http
POST /portal/projects/prj_2k9l/invoices HTTP/1.1
Authorization: Bearer portal_sess_eyJ...
Content-Type: multipart/form-data

(file as multipart field "file"; optional "note" text field)
```

**Response — 201 Created**
```json
{
  "id": "inv_w1x2",
  "fileName": "Animator_May_Invoice.pdf",
  "submittedBy": "Riley Chen",
  "submittedAt": "2026-05-02T13:55:00Z",
  "status": "pending",
  "extractedData": {
    "vendor": "Contract Animator LLC",
    "invoiceNumber": "CA-2026-001",
    "invoiceDate": "2026-05-01",
    "currency": "USD",
    "total": 12000,
    "confidence": "high"
  }
}
```

**Notes**
- Same flow as internal invoice queue.
- Producer must approve before ledger entry created.
- Permission required: `submitInvoices`.

#### `GET /portal/projects/:id/submissions`

Developer's own submission history.

**Request**
```http
GET /portal/projects/prj_2k9l/submissions HTTP/1.1
Authorization: Bearer portal_sess_eyJ...
```

**Response — 200 OK**
```json
{
  "projectId": "prj_2k9l",
  "summary": {
    "budgetChanges": { "pending": 1, "approved": 3, "rejected": 1 },
    "invoices": { "pending": 1, "approved": 8, "rejected": 0 }
  },
  "budgetChanges": [
    {
      "batchId": "bch_x7p2",
      "status": "pending",
      "submittedAt": "2026-05-02T13:45:00Z",
      "changeCount": 3,
      "totalDelta": 36000
    }
  ],
  "invoices": [
    {
      "id": "inv_w1x2",
      "fileName": "Animator_May_Invoice.pdf",
      "status": "pending",
      "submittedAt": "2026-05-02T13:55:00Z",
      "total": 12000
    }
  ]
}
```

### Permissions Summary (Developer Portal)

| Endpoint | Required permission/condition |
|---|---|
| `POST /portal/sessions` | Valid invitation token OR existing credentials |
| `GET /portal/projects/:id/budget` | Portal session, project access, `viewBudget` |
| `POST /portal/projects/:id/budget/changes` | Portal session, project access, `submitBudgetChanges` |
| `POST /portal/projects/:id/budget/rows` | Portal session, project access, `submitBudgetChanges` |
| `POST /portal/projects/:id/invoices` | Portal session, project access, `submitInvoices` |
| `GET /portal/projects/:id/submissions` | Portal session, project access |

### Rate Limiting

| Endpoint | Limit |
|---|---|
| `POST /portal/sessions` | 5 attempts / IP / minute |
| `POST /portal/projects/:id/budget/changes` | 20 / hour / portal user |
| `POST /portal/projects/:id/invoices` | 50 / day / portal user |
| `POST /portal/projects/:id/budget/rows` | 10 / hour / portal user |

### Data Scope Restrictions

Portal users **cannot** see:
- Other projects in the studio
- Studio Insights, Studio Sales, Studio Social
- User management
- Audit log of internal staff actions
- Any ledger entries except their own submitted invoices
- Other developers' submissions
- Reconciliation, Top Sheet, Variance, Insights, Rollup
- Notes (Creative or Meeting)
- P&L Projection, One Sheet, Amendments page
- Sales data
- Documents (unless explicitly shared in future enhancement)

### Notifications

| Event | Notify |
|---|---|
| Invitation accepted | Inviting producer |
| Budget change submitted | Users with `approveBudgetChanges` |
| Budget change approved | Submitting developer |
| Budget change rejected | Submitting developer (with reason) |
| Invoice submitted | Users with `approveInvoices` |
| Invoice approved | Submitting developer |
| Invoice rejected | Submitting developer (with reason) |

### Architecture Notes

1. **Separate subdomain.** Portal runs on `portal.fictions-folio.com`, internal app on `app.fictions-folio.com`. Different cookie domains, different session stores.
2. **Separate user table.** `portal_users` distinct from `users`. No shared auth.
3. **Idempotent invitation acceptance.** If user clicks token twice, second attempt is a no-op.
4. **Invitation cleanup job.** Daily cron purges expired pending invitations.
5. **Audit dual-trail.** Portal actions logged in both portal and main audit logs.

---

# Settings & User Profile

Three modal surfaces for user-facing configuration: **Project Settings**, **Studio Settings**, and **User Profile**.

## Project Settings Modal

Opened from the project sidebar gear icon. Edits project-level metadata.

### Editable Fields

| Field | Type | Default | Storage path |
|---|---|---|---|
| Project Name | Text | Project's current name | `project.name` |
| Studio (label override) | Text | Studio default | `project.studio` |
| Project Icon | Emoji picker | `📁` | `project.icon` |
| Start Date | `YYYY-MM` | Project start | `project.startDate` |
| Month Count | Number 1–120 | 36 | `project.monthCount` |
| Target Release Date | `YYYY-MM` (optional) | empty | `project.targetReleaseDate` |
| Multi-Currency | Toggle | false | `project.multiCurrency` |
| Alt Currency | Dropdown (20 options) | "EUR" | `project.altCurrency` |
| Global Spot Rate | Number | 1.0 | `project.globalSpotRate` |
| Platforms | Multi-select chips | empty | `project.platforms[]` |
| Point Person(s) | Multi-select user chips | empty | `project.pointPerson[]` |

### Calculated Fields

| Field | Formula |
|---|---|
| Project's "tenure" | `today - project.startDate` formatted |
| Months remaining | `monthCount − elapsedMonths` |
| Available currencies | `["USD", ...20 alt currencies]` |
| Available platforms | `studio.platformOptions[]` |
| Available point persons | `studio.users[]` |

### Endpoint

Uses `PATCH /projects/:id` documented in [Portfolio](#portfolio).

## Studio Settings Modal

Opened from the studio menu. Edits studio-level configuration.

### Editable Fields

| Field | Type | Storage path |
|---|---|---|
| Studio Name | Text | `studio.name` |
| Default Platform Set (used for new projects) | Multi-select | `studio.defaultPlatforms[]` |
| Available Platforms | Editable list | `studio.platformOptions[]` |
| Branding (future) | Logo upload | `studio.logo` |

### Endpoint

Uses `PATCH /studios/:id` documented in [Portfolio](#portfolio).

## User Profile Modal

Opened from the user avatar menu. Personal preferences and account management.

### Editable Fields

| Field | Type | Default | Storage path |
|---|---|---|---|
| Display Name | Text | from invitation | `user.name` |
| Email | Email (verification re-required on change) | from invitation | `user.email` |
| Avatar | Image upload | initial-based generated | `user.avatar` |
| UI Scale | Slider 75–125% | 100% | localStorage `fcc_ui_scale` |
| Theme | Dropdown: Auto / Light / Dark | Auto | `user.preferences.theme` |
| Email notifications | Per-event toggles | various | `user.preferences.notifications` |
| Default landing page | Dropdown | "portfolio" | `user.preferences.defaultView` |
| Number format | Locale picker | "en-US" | `user.preferences.numberFormat` |
| Currency display | "Symbol" / "Code" | "Symbol" | `user.preferences.currencyDisplay` |
| Date format | Picker | "MMM YY" | `user.preferences.dateFormat` |

### Email Notification Preferences

| Event | Default |
|---|---|
| `amendment.submitted` (if approver) | on |
| `amendment.approved` (if creator) | on |
| `amendment.rejected` (if creator) | on |
| `budget_change.submitted` (if approver) | on |
| `invoice.submitted` (if approver) | on |
| `weekly_digest` | on |
| `mention_in_note` | on |

### Calculated Fields

| Field | Formula |
|---|---|
| Effective theme | Resolved from "Auto" using OS preference |
| Avatar fallback | First two initials with color hash |

### Endpoints

#### `GET /me`

**Request**
```http
GET /me HTTP/1.1
Authorization: Bearer eyJhbGc...
```

**Response — 200 OK**
```json
{
  "id": "usr_001",
  "studioId": "std_a8f3",
  "name": "Alex Chen",
  "email": "alex@fictions.com",
  "role": "admin",
  "active": true,
  "avatar": "https://cdn.fictions-folio.com/avatars/usr_001.png",
  "projectIds": null,
  "permissions": {
    "editBudget": true,
    "editPhases": true,
    "manageUsers": true
  },
  "preferences": {
    "theme": "dark",
    "uiScale": 100,
    "defaultView": "portfolio",
    "numberFormat": "en-US",
    "currencyDisplay": "Symbol",
    "dateFormat": "MMM YY",
    "notifications": {
      "amendment.submitted": true,
      "weekly_digest": true,
      "mention_in_note": true
    }
  },
  "lastLoginAt": "2026-05-01T09:00:00Z",
  "createdAt": "2025-08-12T14:22:00Z"
}
```

#### `PATCH /me`

**Request**
```http
PATCH /me HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "name": "Alex P. Chen",
  "preferences": {
    "theme": "light",
    "notifications": {
      "weekly_digest": false
    }
  }
}
```

**Response — 200 OK**
```json
{
  "id": "usr_001",
  "name": "Alex P. Chen",
  "preferences": {
    "theme": "light",
    "uiScale": 100,
    "defaultView": "portfolio",
    "notifications": {
      "amendment.submitted": true,
      "weekly_digest": false,
      "mention_in_note": true
    }
  },
  "updatedAt": "2026-05-02T00:00:00Z"
}
```

**Notes**
- `preferences.notifications` is partial-merge.
- Email change triggers verification flow — old email stays active until new one verified.

#### `POST /me/avatar`

**Request**
```http
POST /me/avatar HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: multipart/form-data

(image as multipart field "file")
```

**Response — 200 OK**
```json
{
  "avatarUrl": "https://cdn.fictions-folio.com/avatars/usr_001-v2.png",
  "uploadedAt": "2026-05-02T00:05:00Z"
}
```

**Notes**
- File size cap: 2 MB.
- Allowed types: PNG, JPG, WEBP.
- Server resizes to 256×256 standard.

#### `POST /me/change-password`

**Request**
```http
POST /me/change-password HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "currentPassword": "old-password",
  "newPassword": "new-secure-password"
}
```

**Response — 200 OK**
```json
{
  "passwordChangedAt": "2026-05-02T00:10:00Z",
  "sessionsTerminated": 3,
  "currentSessionPreserved": true
}
```

#### `GET /me/sessions`

**Response — 200 OK**
```json
{
  "currentSessionId": "sess_a1b2",
  "sessions": [
    {
      "id": "sess_a1b2",
      "device": "MacBook Pro (macOS)",
      "browser": "Chrome 124",
      "ipAddress": "203.0.113.42",
      "location": "San Francisco, CA",
      "isCurrent": true,
      "createdAt": "2026-05-01T09:00:00Z",
      "lastActiveAt": "2026-05-02T00:15:00Z"
    },
    {
      "id": "sess_c3d4",
      "device": "iPhone 15 (iOS)",
      "browser": "Safari Mobile",
      "ipAddress": "203.0.113.55",
      "location": "San Francisco, CA",
      "isCurrent": false,
      "createdAt": "2026-04-20T14:00:00Z",
      "lastActiveAt": "2026-05-01T20:30:00Z"
    }
  ]
}
```

#### `DELETE /me/sessions/:sessionId`

**Response — 200 OK**
```json
{
  "terminatedSessionId": "sess_c3d4",
  "terminatedAt": "2026-05-02T00:20:00Z"
}
```

#### `POST /me/logout`

Terminates current session.

**Response — 200 OK**
```json
{
  "loggedOutAt": "2026-05-02T00:25:00Z"
}
```

#### `POST /me/logout-all`

Terminates all sessions including current.

### Permissions Summary (User Profile)

| Endpoint | Required permission |
|---|---|
| `GET /me` | Authenticated |
| `PATCH /me` | Self |
| `POST /me/avatar` | Self |
| `POST /me/change-password` | Self, requires current password |
| `GET /me/sessions` | Self |
| `DELETE /me/sessions/:id` | Self |
| `POST /me/logout` | Self |
| `POST /me/logout-all` | Self |

---

# Cross-Cutting Concerns

A consolidated reference for system-wide design topics that span multiple pages.

## 1. Authentication Strategy

The brief specifies SSO + email/password. Implementation should support:

- **Primary auth:** OAuth/SAML SSO (Google Workspace, Microsoft Entra)
- **Fallback:** email + password with TOTP 2FA
- **Session model:** server-side session tokens (random opaque values). JWT not preferred — revocation matters
- **Cookie:** `__Host-` prefix, `Secure`, `HttpOnly`, `SameSite=Strict`
- **CSRF:** double-submit token for state-changing requests
- **Session lifetime:** 7 days, sliding window

**Two distinct auth contexts:**
1. Studio users — at `app.fictions-folio.com`
2. Portal users (external developers) — at `portal.fictions-folio.com`

These never share session state.

## 2. Multi-Studio Support

Currently the data model assumes one `fcc_studio` record per installation. The schema supports multiple studios at the database level (each studio has an ID, users belong to a studio). For a future SaaS deployment:

- Move from single-studio installation to multi-tenant
- Add studio selector at login (or detect via subdomain: `acme.fictions-folio.com`)
- Cross-studio access becomes explicit invitations (rare)
- Billing scoped per studio

## 3. The Viewer Role Gap

The prototype defines 5 roles in code: `admin`, `producer`, `support`, `finance`, `developer`. The brief specifies a 6th role: **`viewer`** — a read-only stakeholder (board members, external advisors, executives at parent companies who get reports but don't operate).

**Implementation:**
- Add to role enum
- All `permissions: false` by default
- Page access typically restricted to: `home`, `dashboard`, `insights`, `variance`
- Admin can override per-user `rolePages`

## 4. Notification System

Trigger sources:
- Amendment workflow events
- Budget change reviews
- Invoice queue events
- Reconciliation month-close warnings
- Weekly digest cron

Channels:
- In-app notification bell
- Email (via SES/SendGrid)
- (Future) Slack/Discord webhook

Each notification stored in `notifications` table:

```json
{
  "id": "ntf_a1b2",
  "userId": "usr_001",
  "studioId": "std_a8f3",
  "projectId": "prj_2k9l",
  "type": "amendment.submitted",
  "subjectId": "amd_e7f8",
  "title": "Amendment 4 awaits your approval",
  "body": "Alex Chen submitted a $350k amendment for Covenant.",
  "actionUrl": "/projects/prj_2k9l/amendments/amd_e7f8",
  "read": false,
  "createdAt": "2026-05-02T00:00:00Z"
}
```

## 5. Audit Trail

Every state-changing action creates an audit entry. Audit entries are:

- **Append-only** — never modified or deleted
- **Denormalized** — capture user name and role at time of action so audit history survives user deletion
- **Per-project scope** by default; some at studio scope
- **Linkable** — entries reference other entries to capture causation chains

**Production retention:** uncapped (the prototype caps at 200 in-memory). Use partitioning by month for query performance.

## 6. Studio Insights Aggregation Cost

`GET /studios/:id/insights` aggregates data across every project in the studio. With 20 projects × 87 rows × 36 months, that's ~62k cell reads per request.

**Approach:** maintain a materialized view per studio that's incrementally updated on writes:

```sql
CREATE MATERIALIZED VIEW studio_insights_cache AS
SELECT
  studio_id,
  SUM(live_total) as total_live,
  SUM(greenlit_total) as total_greenlit,
  ...
FROM project_summaries
GROUP BY studio_id;
```

Refresh via trigger on cell writes, or via background job every 5 minutes.

## 7. Soft vs Hard Delete

| Entity | Strategy |
|---|---|
| Project | Soft delete with 30-day restore window, then purge |
| Ledger entry | Soft delete (preserves audit trail) |
| Budget row | Soft delete with snapshot before delete |
| User | Deactivate by default; hard delete only on explicit admin action |
| Note | Hard delete (low value to recover) |
| Document | Hard delete (also removes from S3) |
| Snapshot | Hard delete (with restrictions: cannot delete most recent or amendment-referenced) |
| Audit entry | Never deleted |

## 8. Snapshot Storage and Retention

**Storage:**
- Compressed JSON, stored in S3
- Metadata in Postgres (one row per snapshot)
- Each snapshot ~50–500 KB compressed for typical projects

**Retention policy:**
- All snapshots kept for **90 days**
- After 90 days, retain **weekly snapshots** for 365 days
- After 365 days, retain **monthly snapshots** indefinitely
- **Amendment-referenced snapshots** are never purged

**Auto-snapshot triggers:**
- Before destructive operations (row delete, restore, CSV import commit)
- Before greenlight version bump
- Before amendment draft open/discard
- On manual user action

## 9. Idempotency

Critical write endpoints must support `Idempotency-Key` header to prevent duplicate operations on retry:

- `POST /projects` (project creation)
- `POST /grid/import` (CSV commit)
- `POST /amendments/draft/submit`
- `POST /amendments/:id/approve`
- `POST /reconciliation/allocate`
- `POST /invoices` (file upload)

Server should cache the response for the key for 24 hours. Same key + same body returns cached response; same key + different body returns 409 Conflict.

## 10. WebSocket Channels

Two real-time channels per project:

| Channel | Events |
|---|---|
| `projects/:id/grid` | Cell edits, row changes, FX updates, month close/reopen |
| `projects/:id/financial` | Ledger writes, allocations, invoice queue events, reconciliation month close |

Studio-level channel for cross-cutting events:

| Channel | Events |
|---|---|
| `studios/:id/notifications` | New notifications for current user |

Use sticky sessions or pub/sub (Redis) to distribute messages across API replicas.

## 11. File Storage Caps

| File type | Cap (prototype) | Cap (production recommended) |
|---|---|---|
| Ledger attachment | 10 MB | 25 MB |
| Project document | 4 MB | 25 MB |
| Invoice upload | 10 MB | 25 MB |
| Sales CSV | 10 MB | 100 MB (with async processing >5 MB) |
| Avatar | 2 MB | 2 MB |
| Transcript file | (varies) | 50 MB |
| Snapshot | (none) | (uncapped, but compressed) |

For files > 5 MB, use async upload with presigned S3 URLs. Return `202 Accepted` with poll URL.

## 12. Rate Limiting

| Endpoint category | Limit |
|---|---|
| Read endpoints | 600 / min / user |
| Write endpoints | 120 / min / user |
| AI endpoints (`scan-invoice`, `transcript`, `extract-text`) | 100 / day / studio |
| Authentication | 5 / min / IP |
| Portal authentication | 5 / min / IP |
| File uploads | 10 / min / user |
| CSV import | 5 / hour / project |

## 13. Currency Codes

The application supports 21 currency codes:

- **Major:** USD, EUR, GBP, JPY, CAD, AUD, CHF, CNY
- **Asia-Pacific:** KRW, SGD, HKD, NZD, INR
- **Latin America:** BRL, MXN
- **Nordics:** SEK, NOK, DKK
- **Eastern Europe:** PLN, CZK
- **Africa:** ZAR

USD is always the base currency. Multi-currency rows store native amounts; FX cascade converts to USD for display and aggregation.

## 14. Identified Gaps Summary

| ID | Severity | Gap |
|---|---|---|
| **G1** | HIGH | Viewer role not implemented |
| **G2** | HIGH | Auth backend (SSO + email/password) not implemented (acknowledged in brief) |
| **G3** | HIGH | Postgres schema not designed (acknowledged in brief) |
| **G4** | HIGH | Anthropic API key for AI features not configured (acknowledged in brief) |
| **G5** | HIGH | S3 bucket setup for file storage (acknowledged in brief) |
| **G6** | HIGH | Portal authentication isolation (acknowledged in brief) |
| **G7** | MEDIUM | Email service integration not configured |
| **G8** | MEDIUM | Snapshot/audit log production retention not implemented |
| **G9** | MEDIUM | Audit log capped at 200 in prototype — uncap for production |
| **G10** | MEDIUM | QuickBooks integration is stubbed — production needs real CSV parser per QB version |
| **G11** | MEDIUM | PDF export uses `window.print()` — production needs server-rendered PDFs |
| **G12** | MEDIUM | Multi-tenant deployment not yet operational |
| **G13** | LOW | No one-click reconciliation auto-match in UI |
| **G14** | LOW | No ledger search box |
| **G15** | LOW (cosmetic) | Reports view is dead code (auto-redirects to insights) |
| **G16** | ARCHITECTURE | P&L math duplicated 3 times in code — must consolidate at API level |
| **G17** | MEDIUM | Reconcile commit can mutate `row.live` AND queue changeLog — need to pick one path |
| **G18** | ARCHITECTURE | Marketing Budget page auto-migrates on view mount — fragile |
| **G19** | HIGH | DevPortal writes rows directly to project state in prototype (line 11705) — must funnel through approval queue in production |

## 15. Recommended Tech Stack

Given the brief's constraints:

| Layer | Recommendation |
|---|---|
| **API server** | Node.js (Fastify) or Python (FastAPI) |
| **Database** | PostgreSQL 16 with row-level security |
| **Cache** | Redis (sessions, ETags, rate limits, materialized aggregations) |
| **Object storage** | S3 (or compatible: Cloudflare R2, Backblaze B2) |
| **Auth** | Auth0 / WorkOS / Stytch for SSO; bcrypt for password hashing |
| **Email** | SES or SendGrid |
| **Background jobs** | BullMQ (Node) or Celery (Python) |
| **AI** | Anthropic API (Claude Sonnet/Haiku for invoice scanning, transcript summarization) |
| **PDF generation** | Puppeteer (headless Chrome) for server-rendered exports |
| **Real-time** | WebSocket (raw or socket.io) with Redis pub/sub |
| **Frontend** | React 18 (already prototyped) + TanStack Query + Zustand |
| **CSV parsing** | PapaParse (frontend, already in use) + Python pandas (server bulk import) |
| **Monitoring** | Datadog or Grafana + Prometheus |

## 16. Database Schema High-Level Outline

```
studios
  id, name, platform_options, role_pages, default_platforms, created_at

users
  id, studio_id (FK), name, email, role, project_ids[], password_hash,
  preferences (jsonb), avatar_url, last_login_at, created_at

portal_users
  id, name, email, password_hash, created_at, last_login_at

portal_invitations
  id, studio_id (FK), project_id (FK), email, name, permissions[],
  status, token_hash, expires_at, accepted_at, created_at

projects
  id, studio_id (FK), name, studio (label), icon, start_date, month_count,
  multi_currency, alt_currency, global_spot_rate, target_release_date,
  platforms[], point_person[], greenlit_version, greenlit_date,
  greenlit_locked, greenlit_editing, master_budget (jsonb),
  marketing_budget (jsonb), created_at, deleted_at

phases (live + greenlit shadow)
  project_id (FK), mode (live/greenlit), id, name, color, months,
  description, sort_order

phase_assignments
  project_id (FK), mode, month_key, phase_id

rows
  id, project_id (FK), section_id, subsection_id, meta (jsonb),
  currency_override, created_at, deleted_at

cells
  row_id (FK), month_key, mode, value
  (composite PK: row_id, month_key, mode)

cell_rates
  row_id (FK), month_key, rate

spot_rates
  project_id (FK), month_key, rate

closed_months
  project_id (FK), month_key, closed_at, closed_by

ledger_entries
  id, project_id (FK), invoice, payee, original_amount, original_currency,
  total_billed, status, date, invoice_date, category, description,
  attachment_meta (jsonb), created_at, deleted_at

allocations
  id, ledger_entry_id (FK), row_id (FK), month_key, amount

invoice_queue
  id, project_id (FK), file_meta (jsonb), submitted_by, submitted_at,
  status, note, extracted_data (jsonb), reviewed_by, reviewed_at

amendments
  id, project_id (FK), status, current_gl_version, new_gl_version,
  requested_by, submitted_at, approved_by, approved_at, reason,
  group_deltas (jsonb), checklist (jsonb), snapshot_id (FK)

change_log_batches (budget changes from portal/recon)
  id, project_id (FK), submitted_by, submitted_at, source, status, note

change_log_items
  id, batch_id (FK), row_id (FK), month_key, old_value, new_value

snapshots
  id, project_id (FK), action, taken_at, taken_by, s3_key, size_bytes,
  stats (jsonb)

audit_log
  id, project_id (FK), studio_id (FK), user_id, user_name, user_role,
  action, action_type, detail, extra (jsonb), created_at, related_audit_ids[]

sales_data
  project_id (FK), platform, date, region, units, revenue, refunds, ...

wishlist_data
  project_id (FK), platform, date, adds, deletes, purchases

notes
  id, project_id (FK), type, title, date, content, tags[],
  created_at, updated_at

documents
  id, project_id (FK), file_meta (jsonb), s3_key, uploaded_at, uploaded_by

milestones
  project_id (FK), month_key, build_info, notes, dropbox_folder, updated_at

notifications
  id, user_id (FK), type, subject_id, title, body, action_url, read, created_at
```

## 17. Migration Path from Prototype

The prototype stores everything in localStorage as 3 keys per project. Migration to backend should:

1. **Phase 1:** Build read-only backend that mirrors localStorage shape
2. **Phase 2:** Migrate writes one page at a time, starting with high-value (Ledger, Reconciliation)
3. **Phase 3:** Migrate the Grid (highest write traffic; needs WebSocket from day 1)
4. **Phase 4:** Replace localStorage entirely; add multi-user real-time sync
5. **Phase 5:** Add dev portal as separate deployment

For each existing user, provide a one-time export tool that uploads their localStorage state to the backend.

---

**End of analysis.**

This document covers all 24 pages identified in the prototype, plus the foundational concepts, cross-cutting concerns, and recommended production architecture. Page-by-page breakdowns include editable fields, calculated fields with formulas, complete REST endpoint specifications with request/response samples, permission requirements, gap analysis, and notes for backend implementation.

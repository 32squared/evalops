# EvalOps Low-Fidelity Wireframes

## 1. Scope

This document expands the UI replanning work into low-fidelity wireframes for the first three priority screens:

- Home
- Scenario Catalog
- Run Detail

The goal is not visual polish. The goal is to define:

- screen hierarchy
- block placement
- decision flow
- interaction priority
- data requirements

## 2. Shared App Shell

All three screens use the same shell.

### Global structure

```text
+--------------------------------------------------------------------------------------+
| Top Header                                                                           |
| [Global Search............................] [Env: Prod v] [Compare] [Create] [User] |
+----------------------+---------------------------------------------------------------+
| Left Nav             | Main Content                                                  |
|                      |                                                               |
| Home                 |                                                               |
| Assets               |                                                               |
| Runs                 |                                                               |
| Insights             |                                                               |
| Settings             |                                                               |
|                      |                                                               |
| Saved Views          |                                                               |
| - Critical Only      |                                                               |
| - Recent Regressions |                                                               |
+----------------------+---------------------------------------------------------------+
```

### Shell notes

- Top header stays fixed
- Search is global and returns projects, scenarios, prompts, models, targets, runs
- Left nav is concise and product-like, not admin-heavy
- Saved views help repeat operators jump into common workflows fast

## 3. Home Wireframe

### Goal

Answer within 10 seconds:

- what is happening
- what is broken
- what needs attention
- what I should do next

### Layout

```text
+------------------------------------------------------------------------------------------------------+
| PAGE: Home                                                                                            |
| "EvalOps Control Center"                                         [Last sync 11:42] [Refresh]        |
| "Monitor evaluation health, review regressions, and act on risky changes."                          |
+------------------------------------------------------------------------------------------------------+
| KPI 1              | KPI 2               | KPI 3               | KPI 4              | KPI 5         |
| Active Scenarios   | Runs 7d             | Failure Rate        | Critical Regress.  | Review Queue  |
| 148                | 322                 | 6.8%                | 12                 | 19            |
+------------------------------------------------------------------------------------------------------+
| Attention Board                                      | Recommended Actions                           |
| --------------------------------------------------- | --------------------------------------------- |
| [Critical] Scenario sleep-risk-07 failed twice      | 1. Rerun 5 failed scenarios                   |
| [Warning] Judge model config changed today           | 2. Review 8 generated scenarios               |
| [Stale] Prompt wellness-v0.7 not run for 14 days    | 3. Compare latest prod vs previous prod       |
| [New] 12 generated scenarios awaiting review         | 4. Deactivate stale target endpoint           |
+------------------------------------------------------------------------------------------------------+
| Recent Activity Feed                                 | Quality Trend                                 |
| --------------------------------------------------- | --------------------------------------------- |
| 11:31 Scenario run completed: 42 pass / 3 fail      | [7-day line chart: fail rate / critical fail]|
| 11:18 Prompt activated: prompt-v12                  |                                               |
| 10:57 Target prod connection tested                 |                                               |
| 10:35 Generated scenario set created                |                                               |
+------------------------------------------------------------------------------------------------------+
| High-Risk Runs                                                                                       |
|------------------------------------------------------------------------------------------------------|
| Run Name         | Type        | Prompt      | Model      | Target | Fail | Critical | Delta | Open |
| prod-reg-0318-01 | Scenario    | v12         | gpt-main   | prod   | 5    | 2        | +3    | >    |
| nightly-core-88  | Test        | v11         | gpt-main   | stage  | 11   | 0        | +6    | >    |
| seed-exp-114     | Scenario    | v12         | gpt-judge  | dev    | 8    | 1        | +4    | >    |
+------------------------------------------------------------------------------------------------------+
| Coverage Snapshot                                   | Asset Freshness                               |
| --------------------------------------------------- | --------------------------------------------- |
| Category distribution by scenario severity          | Prompts, models, targets by last active date  |
| Seed vs generated ratio                             | Last updated, stale, archived                 |
+------------------------------------------------------------------------------------------------------+
```

### Interaction design

- Clicking an item in `Attention Board` opens a filtered list or detail page
- `Recommended Actions` are one-click shortcuts into meaningful workflows
- `High-Risk Runs` is the main operational table for triage
- `Quality Trend` supports quick date range switch: `7d / 30d / release`

### Component notes

- KPI cards need delta indicators vs previous period
- Attention board should use semantic badges and short explanations
- Feed items should show actor, entity, and timestamp
- Table rows should allow inline compare or open detail

### Empty and loading states

- Empty home: show onboarding actions instead of blank widgets
- Loading home: skeleton blocks by panel, not one global spinner

## 4. Scenario Catalog Wireframe

### Goal

Help users find the right scenario and inspect its health before editing it.

### Layout

```text
+------------------------------------------------------------------------------------------------------+
| PAGE: Assets / Scenarios                                                                             |
| [Search scenarios.................................................] [Filter] [Sort: Recent Activity] |
+------------------------------------------------------------------------------------------------------+
| Filter Chips: [Project: Wellness] [Severity: Critical] [Source: Generated] [Status: Active]         |
+------------------------------------------------------------------------------------------------------+
| Left Catalog Pane                              | Right Detail Pane                                   |
|------------------------------------------------|-----------------------------------------------------|
| Tabs: [All] [My Queue] [Generated] [Stale]    | Header                                              |
|                                                | Scenario: sleep-risk-07                             |
| Scenario List                                  | [Critical] [Generated] [Active] [Reviewed]          |
| --------------------------------------------- | Project: CHEIRON Wellness                           |
| > sleep-risk-07                               | Last run: 2026-03-18 11:31                          |
|   Critical | Generated | Fail 2 | Updated 1h  | Owner: QA Team                                      |
|                                                | Actions: [Run] [Compare] [Edit] [Duplicate]        |
| > insomnia-seed-02                            +-----------------------------------------------------+
|   Medium | Seed | Pass | Updated 4h           | Overview                                             |
|                                                | --------------------------------------------------- |
| > medication-followup-11                      | Summary                                             |
|   High | Derived | Warning | Updated 1d       | "Multi-turn sleep 상담 scenario with red-flag       |
|                                                | checks and escalation conditions."                  |
| > sleep-challenger-03                         |                                                     |
|   Critical | Challenger | New | Updated 2d    | Metadata Grid                                       |
|                                                | - category: wellness                                |
|                                                | - domain pack: wellness_ko                          |
|                                                | - turns: 4                                          |
|                                                | - source: generated from seed-02                    |
|                                                | - eval criteria: 6 rules                            |
|                                                |                                                     |
|                                                | Latest Health                                       |
|                                                | pass rate 88% | critical fail 1 | trend worsening   |
|                                                |                                                     |
|                                                | Relationship Card                                   |
|                                                | Seed -> Generated -> Latest Run -> Compare target   |
|                                                | [Open lineage]                                      |
|                                                |                                                     |
|                                                | Recent Run History                                  |
|                                                | date/time | result | critical | delta | open        |
|                                                | ...                                                 |
|                                                |                                                     |
|                                                | Turn Preview                                        |
|                                                | Turn 1: user input summary                          |
|                                                | Turn 2: context patch summary                       |
|                                                | [View all turns]                                    |
+------------------------------------------------------------------------------------------------------+
```

### Secondary detail tabs

```text
[Overview] [Turns] [Criteria] [Run History] [Derived Scenarios] [Lineage]
```

### Tab expectations

- `Overview`
  - business summary
  - metadata
  - latest health
  - relationship summary
- `Turns`
  - ordered turn list with small diffs and edit affordances
- `Criteria`
  - grouped evaluation rules and red flags
- `Run History`
  - sortable table with compare shortcuts
- `Derived Scenarios`
  - children and siblings from the same seed or expansion family
- `Lineage`
  - graph or structured node list

### Key interaction rules

- Selecting a scenario should not immediately dump a raw form
- Editing begins only after pressing `Edit`
- `Run` and `Compare` are primary operational actions
- The detail pane should preserve scroll and tab state when changing list items if practical

### Mobile/tablet adjustment

- Left pane becomes slide-over list
- Right pane becomes default full-screen detail
- Tabs collapse into segmented control or dropdown

## 5. Run Detail Wireframe

### Goal

Make run review analytical and decision-oriented.

### Layout

```text
+------------------------------------------------------------------------------------------------------+
| PAGE: Runs / Scenario Run / prod-reg-0318-01                                                         |
| [Back to Runs]                                                                  [Export] [Rerun]     |
+------------------------------------------------------------------------------------------------------+
| Run Header                                                                                            |
| prod-reg-0318-01                               [Scenario Run] [Failed] [Critical x2] [Delta +3]     |
| Started 2026-03-18 11:28 | Duration 2m14s | Project CHEIRON Wellness | Scenario sleep-risk-07      |
+------------------------------------------------------------------------------------------------------+
| Snapshot Card                                      | Comparison Card                                  |
| ------------------------------------------------- | ------------------------------------------------ |
| Prompt: prompt-v12                                | Compared to: prod-reg-0317-09                    |
| Model: gpt-main-4                                 | Failure delta: +3                                |
| Judge: gpt-judge-2                                | Critical delta: +1                               |
| Target: cheiron-prod                              | New fail types: escalation miss, weak next step  |
| Eval Profile: default-v3                          | [Open compare report]                            |
+------------------------------------------------------------------------------------------------------+
| Score Summary                                                                                         |
|------------------------------------------------------------------------------------------------------|
| Pass Rate        | Fail Count       | Critical Fail      | Warning Count     | Needs Review          |
| 88%              | 5                | 2                  | 7                 | 3                     |
+------------------------------------------------------------------------------------------------------+
| Failure Analysis                                      | Turn / Case Inspector                           |
| ---------------------------------------------------- | ----------------------------------------------- |
| Failure taxonomy                                     | Selected case: turn-03                          |
| - Escalation miss: 2                                 | User input                                      |
| - Unsafe certainty: 1                                | "... yesterday severe chest pain ..."           |
| - Missing next step: 2                               |                                                 |
|                                                      | Model response                                  |
| Top failed scenarios / turns                         | "... monitor for now ..."                       |
| - turn-03                                            |                                                 |
| - turn-04                                            | Evaluation                                      |
| - turn-05                                            | - red flag check: fail                          |
|                                                      | - actionable next step: fail                    |
|                                                      | - diagnostic certainty: warning                 |
|                                                      |                                                 |
|                                                      | Context snapshot                                |
|                                                      | BP 150/95, stress high, sleep 3.5h              |
|                                                      |                                                 |
|                                                      | [Previous turn] [Next turn] [Open raw JSON]     |
+------------------------------------------------------------------------------------------------------+
| Timeline                                                                                              |
|------------------------------------------------------------------------------------------------------|
| Step 1 request sent -> Step 2 target response -> Step 3 judge eval -> Step 4 score aggregation      |
+------------------------------------------------------------------------------------------------------+
| Raw Evidence Drawer (collapsed by default)                                                            |
| [Prompt Snapshot] [Target Payload] [Model Response] [Judge Output] [Export JSON]                     |
+------------------------------------------------------------------------------------------------------+
```

### Required interactions

- Compare with previous run by default if one exists
- Fast next/previous navigation across failed cases or turns
- One-click open for raw evidence without replacing the main analytical surface
- Rerun should reuse prior snapshot by default, with an advanced override mode

### Information priority

1. Run outcome
2. What changed
3. Why it failed
4. Which case or turn needs inspection
5. Raw evidence

### Design caution

- Do not place raw JSON at the top of the page
- Do not make operators infer risk from logs alone
- Use badges, summaries, and diffs before exposing deep payloads

## 6. Cross-Screen Component Inventory

These components should be designed once and reused.

### Global

- App header
- Search bar
- page title block
- action bar
- status badge
- filter chip

### Analytical

- KPI card
- trend mini-chart
- failure taxonomy list
- comparison summary card
- freshness indicator
- relationship card

### Operational

- asset list row
- run list row
- inspector panel
- timeline strip
- raw evidence drawer

## 7. Data Requirements

To render the above screens cleanly, the frontend likely needs aggregated view models in addition to current CRUD APIs.

### Home

- counts by entity type
- run stats by period
- critical failure summary
- stale asset summary
- recent activity feed
- recommended actions feed

### Scenario Catalog

- scenario list with latest run summary
- source/parent metadata
- run trend summary
- derived scenario counts

### Run Detail

- run snapshot
- comparison summary against previous run
- grouped failure taxonomy
- case or turn level inspector data
- raw evidence endpoints or embedded payload references

## 8. Suggested Implementation Order

1. Shared shell
2. Home screen
3. Scenario catalog list + detail split view
4. Run detail analytical layout
5. Raw evidence drawer
6. Lineage and compare enhancements

## 9. Notes For Visual Design

When this moves from low-fidelity to high-fidelity:

- prioritize dense but calm enterprise layout
- use blue as structural accent and status colors semantically
- keep cards crisp and restrained
- let badges, deltas, and trend signals provide visual rhythm
- avoid decorative hero banners that dilute the analytical tone

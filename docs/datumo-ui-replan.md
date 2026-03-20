# EvalOps UI Replan

## 1. Background

- Current product: FastAPI-based admin console for LLM evaluation operations
- Current UI characteristics:
  - Form-heavy admin layout
  - Navigation separated by operational function
  - Strong backend capability, but weak discovery and analysis flow
  - Large amount of JSON/debug output exposed directly in the main UI
- Replan goal:
  - Reorganize the product into a metadata/discovery-first experience inspired by Select Star style patterns
  - Preserve existing execution capabilities while making the product feel like an operational intelligence workspace instead of a raw admin tool

## 2. Reference Interpretation

Publicly verifiable sources on March 18, 2026 were limited for a product explicitly named `Datumo` UI, so this plan uses Select Star official materials as the primary reference and infers the UI direction from those sources.

Observed patterns from official materials:

- Select Star describes itself as an intelligent data discovery platform and emphasizes a data portal that helps users "find and understand data" quickly.
- The docs explain that tables, columns, and dashboards are ordered by popularity by default.
- The docs also highlight table overview pages, column-level information ordering, and lineage visualization as core experiences.
- The public site emphasizes Google-like search, data dictionary, business glossary, popularity metrics, lineage, and entity relationships in one place.

Design translation for EvalOps:

- Replace "admin-first" navigation with "discover -> inspect -> execute -> compare -> improve"
- Surface important entities first: project, scenario, prompt, model, target, run
- Make relationships visible: which prompt/model/target created which result, which scenario derived from which seed, which runs regressed
- Use metrics, badges, freshness, popularity, and risk indicators as scanning aids

## 3. Product Direction

### North Star

Build EvalOps as a `test intelligence workspace` for LLM quality operations.

### Product Positioning

The new UI should not feel like a CRUD dashboard. It should feel closer to:

- a metadata catalog for evaluation assets
- a run observability tool for LLM quality
- a lineage explorer for prompt, model, target, scenario, and result relationships

### Core UX Principles

1. Discovery first
   Users should find the right scenario, prompt, or failed run without opening multiple forms.
2. Context before action
   Every execution action should be preceded by a clear context summary.
3. Relationship visibility
   Lineage, dependencies, source/derived status, and latest run context should always be one click away.
4. Progressive disclosure
   Basic summary first, raw payload and JSON later.
5. Operational confidence
   The UI should continuously answer:
   - what changed
   - what failed
   - what is risky
   - what should I run next

## 4. Information Architecture

### Proposed top-level navigation

1. Home
2. Assets
3. Runs
4. Insights
5. Settings

### 4.1 Home

Purpose:

- Show the system state at a glance
- Drive users into the next most meaningful action

Modules:

- Global search
- KPI strip
  - active projects
  - active scenarios
  - runs in last 7 days
  - failure rate
  - critical regressions
- Attention board
  - latest failures
  - stale prompts/models
  - unreviewed scenario runs
- Recent activity feed
- Recommended actions
  - rerun failed scenarios
  - review new generated scenarios
  - compare last two releases

### 4.2 Assets

Purpose:

- Browse and manage operational entities as a catalog

Entity groups:

- Projects
- Scenarios
- Prompts
- Models
- Targets
- Evaluation profiles

Common list experience:

- Search bar
- Faceted filters
- status
- owner or domain
- severity
- source type: seed / generated / derived / challenger
- latest updated date
- default sort by recent activity or importance

Common detail experience:

- Summary header
- Key metadata
- Usage stats
- Related entities
- Latest run health
- Lineage / relationship map
- Timeline / change log
- Action bar

### 4.3 Runs

Purpose:

- Turn execution into a first-class monitoring surface

Sections:

- Test runs
- Scenario runs
- Pipelines
- Compare view

Required views:

- run list with filters
- run detail summary
- failed case explorer
- regression comparison
- export/history

### 4.4 Insights

Purpose:

- Provide analytics instead of raw logs

Sections:

- Failure taxonomy trends
- Scenario risk coverage
- Prompt/model performance comparison
- Drift and regression signals
- Generated scenario quality distribution

### 4.5 Settings

Purpose:

- Keep configuration separate from daily operational browsing

Subsections:

- Prompt defaults
- Model registry
- Target endpoints
- system policies
- API / integration settings

## 5. Screen Strategy

### 5.1 Home screen

Recommended layout:

- Top: global search + environment switcher + quick actions
- Left: KPI and status cards
- Center: activity feed and failing run highlights
- Right: recommended actions and review queue
- Bottom: trend charts and latest comparisons

Why:

- This matches the discovery-and-monitoring posture seen in Select Star style products, but translated to LLM eval operations

### 5.2 Scenario catalog

List columns:

- name
- project
- source type
- severity
- tags
- latest result
- last updated
- owner or generated by

Detail tabs:

- Overview
- Turns
- Evaluation criteria
- Run history
- Derived scenarios
- Lineage

Key design move:

- Move scenario creation/editing out of the default first screen
- Default first view should be discovery and quality status, not the raw form

### 5.3 Run detail

Primary blocks:

- run summary
- environment and config snapshot
- pass/fail breakdown
- critical failures
- per-case or per-turn inspector
- comparison to previous run
- downloadable evidence

Key design move:

- Raw JSON should live in collapsible drawers or a secondary tab

### 5.4 Asset relationship view

Needed graph:

- project -> scenario -> run
- prompt -> model -> target -> run
- seed scenario -> generated scenario -> rerun -> comparison

Key design move:

- Reuse the existing notion of scenario lineage, but make it a broader relationship map for all evaluation assets

## 6. UI Style Planning

### 6.1 Visual concept

Target mood:

- precise
- analytical
- trustworthy
- modern enterprise
- not flashy, but not plain admin either

Recommended visual direction:

- bright workspace background with subtle tone layering
- crisp panels with strong spacing discipline
- restrained color usage with meaningful semantic accents
- data-rich layout with calm typography

### 6.2 Color system

Recommended palette:

- Background: `#F4F7FB`
- Surface: `#FFFFFF`
- Surface alt: `#EEF3F8`
- Primary ink: `#16202B`
- Secondary ink: `#5D6B7C`
- Primary accent: `#1565C0`
- Accent soft: `#DCEBFA`
- Success: `#1F8F5F`
- Warning: `#B7791F`
- Danger: `#C53B3B`
- Divider: `#D7E0EA`

Guidelines:

- Use blue as the structural accent, not as decoration
- Reserve red for risk and failure only
- Use green only for confirmed success or stable status
- Keep most surfaces neutral so badges and charts carry meaning

### 6.3 Typography

Direction:

- Title font: clean, slightly editorial sans serif
- Body font: neutral UI sans serif with Korean support

Recommended stack:

- `"Pretendard Variable", "Pretendard", "Noto Sans KR", sans-serif`

Type scale:

- Page title: 28
- Section title: 20
- Panel title: 16
- Body: 13 to 14
- Meta text: 12

Guidelines:

- Tighten spacing, not font size, to increase density
- Use font weight and color to create hierarchy before using borders

### 6.4 Shape and density

Direction:

- Medium density
- 10 to 14px panel padding rhythm
- 10px card radius
- 6 to 8px control radius

Guidelines:

- Tables and catalog lists should feel dense but breathable
- Forms should be chunked into semantic sections, not long continuous stacks

### 6.5 Component language

Required core components:

- Global search bar
- Filter chips
- Metric cards
- Catalog table/list
- Sticky detail header
- Lineage graph card
- Diff/comparison cards
- Badge system
- Drawer for raw JSON/logs
- Empty-state guidance cards

Badge system proposal:

- Status: active / archived / warning / failed
- Source: seed / generated / derived / challenger
- Criticality: low / medium / high / critical
- Freshness: today / stale / outdated

### 6.6 Motion

Use sparingly:

- tab and page fade-slide transition
- hover elevation on actionable cards
- stagger reveal for dashboard modules
- graph highlight on related-node hover

Avoid:

- decorative motion
- bouncing counters
- overly soft consumer-style transitions

## 7. UX Rewrite Priorities

### Priority 1

- Rebuild navigation and IA
- Add global search and unified catalog patterns
- Redesign Home as an operational overview
- Convert results pages into analysis-first views

### Priority 2

- Redesign scenario detail into overview + tabs
- Move long forms behind edit mode or drawers
- Strengthen run comparison UI
- Introduce richer badge/filter taxonomy

### Priority 3

- Add full asset lineage map
- Add insights dashboards
- Add saved filters and personalized watchlists

## 8. Delivery Plan

### Phase 0. Foundation cleanup

Scope:

- fix text encoding issues visible in the current UI copy
- define design tokens
- inventory reusable UI blocks
- audit API payloads needed for dashboard and catalog views

Deliverables:

- token sheet
- copy cleanup list
- API view-model map

### Phase 1. Shell redesign

Scope:

- replace current sidebar and hero layout
- introduce new navigation
- implement search/header/action pattern
- standardize panel/card/table styles

Deliverables:

- new app shell
- new tokenized CSS variables
- responsive layout baseline

### Phase 2. Home and catalog

Scope:

- build Home overview
- build Assets catalog pages
- add list filtering and summary headers

Deliverables:

- home dashboard
- project/scenario/prompt/model/target list views
- shared detail header component

### Phase 3. Scenario and run experience

Scope:

- redesign scenario detail
- redesign test run and scenario run detail
- add compare-focused inspector
- move raw JSON into drawer/tab architecture

Deliverables:

- scenario workspace v2
- run detail v2
- compare panel

### Phase 4. Insights and lineage

Scope:

- analytics and trends
- relationship graph
- regression intelligence panels

Deliverables:

- insights page
- lineage map
- regression summary widgets

## 9. Suggested Working Order for This Repository

Given the current repository structure, the practical implementation order is:

1. `app/ui/styles.css`
   - introduce design tokens and new layout system
2. `app/ui/index.html`
   - replace current tab-first shell with discovery-first shell
3. `app/ui/app.js`
   - separate page rendering concerns from raw CRUD wiring
4. API aggregation layer
   - add summary endpoints if Home and Insights require combined metrics
5. progressive componentization
   - if the UI grows further, consider moving from static JS rendering to a component-based frontend

## 10. Planning Decisions To Confirm Before Implementation

1. Is the product staying as an internal admin tool, or should this new UI be safe for wider business stakeholders?
2. Should Home optimize for daily operators, or for leadership/reporting visibility as well?
3. Do we want a strict catalog metaphor like Select Star, or a hybrid with stronger workflow guidance?
4. Is lineage visualization a must-have in phase 1, or can it arrive after Home and Runs are stabilized?

My recommendation:

- Target users first: QA operator + prompt engineer + product owner
- Phase 1 should focus on shell, Home, and scenario/run discovery
- Lineage should start as a compact relationship card, then expand to a full graph later

## 11. Immediate Next Actions

Recommended next sprint:

1. Freeze the new IA and screen list
2. Create a UI token set and component inventory
3. Redesign `Home`, `Scenario Catalog`, and `Run Detail` first
4. Refactor current raw forms into edit drawers and sectioned panels
5. Fix broken or unreadable copy/encoding before visual polish

## 12. References

- Select Star docs home: https://docs.selectstar.com/
- Select Star product messaging example: https://www.selectstar.com/data-management/redshift-sigma

Inference note:

- The exact `Datumo` product UI could not be verified from a current public product page during this planning pass, so the visual and structural direction above is an interpretation of publicly available Select Star materials plus the needs of this repository's EvalOps workflow.

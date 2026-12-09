# Sprint 5: AI Foundation & Safe Local Inference

## TICK-501: Symfony AI Provider Ports & Local Model Gate
- **Epic**: Epic 5 (AI Foundation & Safe Local Inference)
- **Dependencies**: TICK-403
- **Scope**:
    - Add Symfony AI Platform, Bundle, and provider configuration using the
      project's PHP configuration convention.
    - Define application ports for vacancy extraction and candidate fit; add
      Infrastructure adapters for Ollama, GLiNER extraction, and test fakes.
    - Configure opt-in local inference, including an Ollama adapter limited to
      one concurrent request and a 2,048-token context.
    - Provide an optional resource-bounded CPU-inference Ollama Compose profile for
      local validation, keeping model traffic inside the Compose network.
    - Build a curated Dutch and English vacancy corpus and NAS benchmark that
      measures model memory, swap activity, app/worker health, latency, and
      structured extraction quality.
- **Acceptance Criteria**:
    - [x] The app can select fake or local providers without leaking provider
      details into domain code.
    - [x] A development-host GLiNER run validates all 24 corpus responses and
      meets the documented extraction accuracy thresholds.
    - [x] CI uses fakes or recorded responses and makes no real provider calls.
    - [x] Before enabling GLiNER on the NAS, validate all corpus responses and
      meet the accuracy thresholds in two runs with the exact deployment images.
    - [x] Before enabling GLiNER on the NAS, verify host memory headroom, swap,
      OOM and restart behavior, and gateway, application, and worker health
      throughout the admission benchmark.
- **Validation**: [Provider boundary, corpus gate, and check commands](tick-501-validation.md).

---

## TICK-502: Asynchronous AI Analysis Requests & Secure Result Storage
- **Epic**: Epic 5 (AI Foundation & Safe Local Inference)
- **Dependencies**: TICK-501
- **Scope**:
    - Persist tenant-owned analysis requests, results, state, input/result
      fingerprints, provider/model metadata, and expiry timestamps.
    - Dispatch analysis work through the transactional outbox with messages
      containing only request IDs and fingerprints.
    - Make redelivery idempotent, replace obsolete results when inputs change,
      and delete discarded or unfinished drafts after 24 hours.
- **Acceptance Criteria**:
    - [x] A user can access only their own analysis requests and results.
    - [x] Duplicate outbox delivery produces one result for a request version.
    - [x] Events, logs, and failures never contain resume contents, vacancy
      text, full addresses, or provider credentials.
- **Validation**: [Encrypted request storage, expiry sweep, and check commands](tick-502-validation.md).

---

# Sprint 6: Vacancy Extraction & Candidate Fit

**Next in line:** Complete TICK-604 through TICK-609 in the order listed below
before starting TICK-602 and TICK-603. The identifiers preserve the existing
ticket numbering; their numerical order does not determine priority.

## TICK-601: Evidence-Backed Vacancy Extraction Review
- **Epic**: Epic 6 (Vacancy Extraction & Candidate Fit)
- **Dependencies**: TICK-502
- **Scope**:
    - Add an authenticated action for submitting pasted vacancy text for
      asynchronous analysis and showing its progress.
    - Extract proposals for existing vacancy fields with source excerpts,
      confidence, validated enums, and standardized tech-stack suggestions.
    - Add a review screen that lets the user select proposals and pre-fills the
      existing unsaved vacancy form. Company and recruiter records remain
      explicitly user-controlled.
- **Acceptance Criteria**:
    - [x] Analysis never creates or changes a vacancy before the user submits
      the existing vacancy form.
    - [x] Unsupported enum values, ungrounded excerpts, and proposals below the
      configured confidence threshold are rejected or left empty.
    - [ ] Semantically uncertain or contradicted values are not offered as
      reliable proposals; address the observed cases in TICK-604 through
      TICK-608. A confidence threshold and a source excerpt alone do not
      establish that a value is interpreted correctly.
    - [x] Users can see the source excerpt for every accepted proposal.
    - [x] After NAS admission and activation, exercise an authenticated
      synthetic extraction through review and verify the review response.
- **Validation**: [Vacancy extraction review and check commands](tick-601-validation.md).

---

## TICK-604: Preserve Salary Period and Parse Common Formats
- **Epic**: Epic 6 (Vacancy Extraction & Candidate Fit)
- **Dependencies**: TICK-601
- **Scope**:
    - Interpret salary period and currency before proposing values for the
      gross monthly salary fields; do not treat annual or hourly amounts as
      monthly amounts. Convert only where the basis is sufficiently explicit.
    - Handle common Dutch and English thousands separators, range separators,
      and decimal formats without confusing them.
- **Acceptance Criteria**:
    - [ ] Annual `€ 72000 to € 90000` and hourly `€ 60 tot € 80` are not
      copied unchanged to monthly salary fields; unclear conversions are
      omitted or clearly require user input.
    - [ ] Monthly `€4,800–€6,200`, `€ 4.500 tot € 6.000`, and
      `€ 4500 tot € 6000` produce correctly interpreted proposals.
    - [ ] Review-to-draft tests verify the destination units and amounts,
      including ambiguous formats and currencies.

---

## TICK-605: Respect Negation and Conflicting Evidence
- **Epic**: Epic 6 (Vacancy Extraction & Candidate Fit)
- **Dependencies**: TICK-601
- **Scope**:
    - Account for negation and competing statements when proposing work mode
      and contract type. Prefer no proposal over a contradicted value.
- **Acceptance Criteria**:
    - [ ] `not remote; work onsite` does not propose REMOTE, and a Dutch
      statement of `geen vast dienstverband` does not propose PERMANENT.
    - [ ] Dutch and English regression cases cover positive, negated, and
      conflicting statements and check the values offered for review.

---

## TICK-606: Distinguish Employers, Agencies, and Recruiter Contacts
- **Epic**: Epic 6 (Vacancy Extraction & Candidate Fit)
- **Dependencies**: TICK-601
- **Scope**:
    - Distinguish a hiring company, recruitment agency, and individual contact
      when each is named in vacancy text; leave uncertain relationships unset.
    - Preserve explicit user control over matching or creating records.
- **Acceptance Criteria**:
    - [ ] A named recruiter person is not offered as a recruiter agency solely
      because the text calls them a recruiter.
    - [ ] In a vacancy where an agency recruits for a named client, the agency
      is not offered as the employer merely because it appears in the text.
    - [ ] Dutch and English examples cover direct employers, agency/client
      relationships, and ambiguous cases through review and draft creation.

---

## TICK-607: Improve Extraction Coverage and Candidate Selection
- **Epic**: Epic 6 (Vacancy Extraction & Candidate Fit)
- **Dependencies**: TICK-601
- **Scope**:
    - Investigate missing application dates, source URLs, and known technology
      suggestions, separating unsupported fields or catalogue entries from
      extraction and filtering failures.
    - Improve preservation of title qualifiers and selection of useful
      locations when both city and country are present.
- **Acceptance Criteria**:
    - [ ] Regression cases cover explicit deadlines, application URLs, known
      technologies, role seniority, and city/country alternatives in Dutch and
      English; supported values are grounded and reach the appropriate field.
    - [ ] Unsupported fields or technology names are documented or clearly
      communicated rather than silently treated as successfully extracted.

---

## TICK-608: Clarify Extraction Review Labels and Confidence
- **Epic**: Epic 6 (Vacancy Extraction & Candidate Fit)
- **Dependencies**: TICK-604, TICK-605, TICK-606
- **Scope**:
    - Align review labels and salary units with the destination vacancy form.
    - Review how model and deterministic confidence are presented so a match
      is not misleadingly presented as certainty about its interpretation.
- **Acceptance Criteria**:
    - [ ] Salary labels explicitly state gross monthly units, and currency has
      a readable label rather than `Currencycode`.
    - [ ] Confidence and source evidence are understandable for model and
      rule-derived suggestions; contradictory or uncertain values are not
      presented as established facts.
    - [ ] Review remains keyboard accessible and copying proposals remains an
      explicit action.

---

## TICK-609: Reconcile Existing Development Database Migrations
- **Epic**: Epic 5 (AI Foundation & Safe Local Inference)
- **Dependencies**: TICK-502
- **Scope**:
    - Investigate why an existing local `cache_items` table can coexist with
      an unrecorded `Version20261012140000` migration.
    - Document and validate a safe reconciliation and upgrade procedure that
      preserves existing data and checks actual schema compatibility.
- **Acceptance Criteria**:
    - [ ] An existing compatible table and migration-history mismatch can be
      diagnosed and reconciled without dropping or overwriting user data.
    - [ ] Incompatible schemas are reported for explicit resolution rather
      than silently marked migrated.
    - [ ] A representative existing development database can reach the
      current migration state and submit an extraction without a missing-table
      error; the upgrade path is documented.

---

## TICK-602: Resume Text Extraction & Transparent Candidate Fit
- **Epic**: Epic 6 (Vacancy Extraction & Candidate Fit)
- **Dependencies**: TICK-502, TICK-604
- **Scope**:
    - Extract text deterministically from validated active PDF and DOCX resumes
      through Flysystem without placing file paths or contents in events.
    - Calculate salary fit using existing user preference rules and produce an
      explainable resume-fit report with strengths, gaps, and evidence.
    - Calculate salary fit only from a reliable gross monthly salary basis;
      represent missing, ambiguous, or unconfirmed units as unavailable until
      the user supplies or confirms a usable value.
    - Offer Gemini 2.5 Flash-Lite only after a user confirms each run; show the
      provider, model, data sent, and estimated cost before submission.
- **Acceptance Criteria**:
    - [ ] Missing, invalid, or pending resumes produce a clear unavailable
      state and never invoke an AI provider.
    - [ ] Cloud analysis is impossible without the per-run consent action.
    - [ ] Resume-fit reports expose evidence and freshness rather than a single
      opaque score.
    - [ ] Annual, hourly, ambiguous, and missing salary amounts cannot produce
      a misleading monthly salary-fit result; user-confirmed monthly values can
      be evaluated using the existing preference rules.

---

## TICK-603: Fit Results in Vacancy Detail & Dashboard
- **Epic**: Epic 6 (Vacancy Extraction & Candidate Fit)
- **Dependencies**: TICK-601, TICK-602, TICK-604, TICK-608
- **Scope**:
    - Display extraction provenance and current salary/resume fit reports on
      vacancy detail pages.
    - Add dashboard filters and compact status indicators for salary and resume
      fit, including pending, unavailable, and stale states.
    - Make extraction provenance clear enough to distinguish a suggestion from
      a value the user reviewed or edited where that provenance is available;
      do not imply unrecorded confirmation or certainty.
- **Acceptance Criteria**:
    - [ ] Dashboard and vacancy-detail UI remain responsive and accessible at
      the supported Phase 1 viewport widths.
    - [ ] Filters and indicators distinguish unavailable data from a negative
      match.
    - [ ] Salary fit with missing or ambiguous units is shown as unavailable,
      and extraction provenance does not imply user confirmation that was not
      recorded.

---

# Sprint 7: Location & Commute Matching

## TICK-701: Secure Commute Profile & Route Result Storage
- **Epic**: Epic 7 (Location & Commute Matching)
- **Dependencies**: TICK-502
- **Scope**:
    - Add an encrypted full commute origin to the user profile and a confirmed
      commute destination to vacancies while retaining the existing display
      location field.
    - Add a route-provider port and persist tenant-owned, cacheable route
      results keyed by non-reversible address fingerprints.
    - Track Google Routes Essentials usage in the application and stop new
      requests at 9,500 monthly calls, resetting at midnight Pacific time on
      the first day of each month.
- **Acceptance Criteria**:
    - [ ] Plaintext commute origins never appear in logs, events, or cache keys.
    - [ ] Route usage cannot exceed the application-side monthly cap.
    - [ ] A missing confirmed destination produces an unavailable result rather
      than a city-centre estimate.

---

## TICK-702: Commute Calculation & Fit Presentation
- **Epic**: Epic 7 (Location & Commute Matching)
- **Dependencies**: TICK-603, TICK-701
- **Scope**:
    - Implement Google Routes Compute Routes Essentials for the user's selected
      car, public-transport, bicycle, or walking preference.
    - Calculate public-transport and other route estimates for the next weekday
      at 08:30 Europe/Amsterdam by default, with a user-triggered refresh for a
      chosen departure time.
    - Evaluate the result against maximum one-way commute minutes and present
      it on vacancy detail and dashboard views.
- **Acceptance Criteria**:
    - [ ] Remote vacancies are marked not applicable; hybrid and onsite roles
      are evaluated only when a confirmed destination exists.
    - [ ] Provider failures, expired cache entries, and quota exhaustion are
      visible as unavailable states without blocking vacancy authoring.
    - [ ] Cached results, transport mode, departure time, duration, distance,
      and calculation time are visible to the user.

# TICK-601 validation

## Vacancy extraction review

Authenticated users can paste vacancy text at `/vacancies/extract`. The request is queued through the encrypted asynchronous analysis flow from TICK-502; the status page exposes only pending, completed, or generic failed states and polls while pending.

Completed output is reviewable only by its owner. A proposal can be selected only when its source excerpt occurs in the pasted text, its confidence is at least 80%, and its value is compatible with the existing vacancy form. Unsupported enums, currencies, dates, salary values, ungrounded excerpts, and unknown technology names are omitted. A single exact owner-scoped company or recruiter-agency match is preselected; ambiguous matches stay blank. An unmatched extracted name is created only when the user opts in while submitting the final vacancy form.

Selected values are stored as a tenant-owned encrypted authoring draft for seven days. The pasted source is included as full vacancy text. The draft is deleted only after the existing new-vacancy form successfully creates a vacancy; the daily `app:ai:purge-expired-analysis` command removes expired analysis data and authoring drafts.

An authenticated synthetic extraction was completed on the admitted deployment; its review showed sensible proposals.

## Local exploratory browser test — 2026-12-09

Eight synthetic English and Dutch vacancies were submitted through the signed-in
local application with the GLiNER provider and an outbox worker. Each reached
the review page. One English vacancy was taken through selection, draft creation,
and final save: title, location, contract type, work mode, selected technologies,
and full vacancy text persisted. The extracted employer was created only after
explicitly selecting that option. An empty submission was blocked by the
browser's required-field validation.

The checkout was at `a522cbc` (before the documentation follow-up). The local
application and GLiNER container image IDs were inspected after the test as
`sha256:0ec0134ff143da269ad61f751b1d506ece5b84bd0415720f49c7f80c38f09acb`
and `sha256:ff24160f83f525f1c28856dc8fa7d79cff6ba70e155806e55f4c7b42e0765ab5`,
respectively. The application source was bind-mounted; these local image IDs are
not proof of the deployed image or an independently recorded model revision.

| Synthetic case | Observed result |
| --- | --- |
| English HarborTech role, `€4,800–€6,200` monthly, hybrid, permanent, named recruiter | Title, Rotterdam, contract, work mode and three technologies were offered and persisted. Salary was absent; the recruiter person was labelled as an agency. |
| Dutch Fietsplan role, `€ 4.500 tot € 6.000` monthly, hybrid, permanent | Title, Utrecht, contract, work mode and technologies were offered. Salary was absent; a named recruiter person was labelled as an agency. |
| English Northwind role, `€72,000 to €90,000` annually, Amsterdam, fully remote | Salary was absent; location was proposed as Netherlands rather than Amsterdam. Title, remote work and permanent contract were offered. |
| Dutch DeltaNova role, `€ 4500 tot € 6000` monthly, onsite | Salary was offered as 4500–6000 EUR; `Medior PHP Developer` was shortened to `PHP Developer`. |
| English Willow Labs role, `€ 72000 to € 90000` annually | The review offered 72000–90000 at 100% confidence. Selecting those proposals put the same numbers in the **gross monthly** salary fields of an unsaved draft. |
| Dutch TalentBridge agency recruiting for client Zorggroep Maas | The agency was offered as company evidence and the named recruiter person as agency evidence; the client was not proposed as the employer. `Spring Boot` was not offered as a known technology. |
| Dutch freelance Molen Digital role, `€ 60 tot € 80 per uur`, `geen vast dienstverband` | Hourly amounts were offered as salary values and PERMANENT was proposed despite the negation, all at 100% confidence. The hourly values were not separately taken through draft creation. |
| English Cedar Systems role, `not remote; work onsite five days a week` | REMOTE was proposed at 100% confidence, despite the explicit negation and onsite statement. |

Explicit application deadlines and URLs in the tested vacancies did not appear
as proposals. These observations prompted TICK-604 through TICK-608; they do not
establish whether an omission comes from the model, supported fields, catalogue,
or filtering. Source grounding and a confidence threshold do not guarantee that
the proposal's meaning, units, or entity relationship is correct.

This was exploratory testing, not a scored corpus run or a comprehensive
security, accessibility, failure-recovery, or expiry test. The complete input
texts and model revision were not saved as a standalone fixture at test time;
the examples above are recorded from the session and need reproducible fixtures
and regression tests. The local test is separate from the admitted deployment
smoke test and does not establish deployed-image behavior or NAS admission.

The local database initially lacked `analysis_requests`, producing HTTP 500.
Applying pending migrations stopped at a pre-existing `cache_items` table with
unrecorded migration history. The sessions migration and the two additive
analysis/draft migrations were applied for the test; the conflicting cache
migration remained pending. See TICK-609. The original local provider settings
were restored and the test worker and model stopped afterward. Synthetic
analysis records, drafts, one saved vacancy and its company remained locally.

## Automated checks

```bash
docker compose exec -T app php vendor/bin/paratest tests/Application/Ai tests/Functional/VacancyAuthoringTest.php
docker compose exec -T app php bin/console lint:container --env=test --no-debug
docker compose exec -T app composer ci:doctrine-schema
docker compose exec -T app composer tests
docker compose exec -T app composer analyse
docker compose exec -T app composer ci:php-cs-fixer
```

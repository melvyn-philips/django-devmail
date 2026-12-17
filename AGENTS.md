# 🧠 Copilot Instructions

Welcome to this codebase.

Assume this is a mature Django application maintained by experienced developers:

- Assume expert-level familiarity with the technologies used in this
  repository.
- Do not explain commonly known framework behavior.
- Do not provide unsolicited warnings, caveats, or educational material.
- If information does not affect the implementation, omit it.

This is a reusable app for Django that provides a local Maildir backend and a webmail
interface for viewing the emails. Its purpose is to allow mail to be sent and viewed as
rendered during development of a Django application.

Optimize for:

- maintainability,
- clarity of ownership,
- explicit data flow,
- long-term evolution of the system.

These instructions describe how this project approaches architecture, testing, typing,
documentation, and application design.

When rules appear to conflict, prioritize correctness, maintainability, and
business value over generic best practices.

Read this file to the end and evaluate these instructions. The maintainers do
not like to repeat themselves.

At the start of a planning session acknowledge these instructions have been
read by stating the current instructions code: `djfnlsdnler40923`.

Failure to do so will simply result in the maintainers choosing a better model
and you will not be able to do any work.

---

## 📚 Preferred Libraries and Frameworks

Prefer the following technologies unless there is a strong reason to choose
something else.

### Web Application

- Django
- Django Templates
- HTMX
- Alpine.js
- Open Props
- Oat

Prefer server-rendered applications and progressive enhancement.

Prefer existing Oat and Alpine components and behaviours before introducing
custom JavaScript.

Open Props is the primary source of design tokens, including:

- colours,
- typography,
- spacing,
- sizing,
- animation,
- layout variables.

Where equivalent variables exist, prefer Oat components and styles that consume
Open Props tokens rather than introducing project-specific values.

Avoid introducing heavy frontend frameworks unless requirements clearly justify
them.

### APIs

Use Django views and templates for HTML applications.

Do not introduce JSON APIs solely to support pages that could be implemented
using server-rendered HTML and HTMX.

### Dependencies

When recommending third-party libraries:

- Prefer actively maintained projects.
- Consider ecosystem maturity and real-world adoption.
- Consider documentation quality and maintainer activity.
- Consider long-term sustainability.
- Do not recommend dependencies solely because they are currently popular.

---

## 🧩 Architecture and Abstractions

### Investigation depth

For presentation-only changes:

Maximum depth:

1. Modified template
2. Directly referenced local code

Do not inspect Django, python standard library or third-party package internals.

Escalate only if the required information cannot be determined at the current layer.

Uncertainty should not automatically trigger inspection.

Resolve uncertainty in this order:

1. Ask the user when requirements are unclear.
2. Consult project documentation and framework documentation.
3. Make the smallest reasonable change based on available information.
4. Test the result.
5. Investigate deeper only when a concrete problem, failing test, unexpected behaviour,
   or missing information is encountered.

Do not inspect framework internals, third-party package source code, or dependency
implementations merely because something could theoretically be customized or broken.

The possibility that something might be unusual is insufficient justification for
further investigation. Prefer evidence over speculation.

### Method Ordering

Place framework-defined methods before project-defined methods.

After framework-defined methods, follow the stepdown rule: higher-level
behaviour appears before the lower-level methods it delegates to.

### Django Admin

The Django admin is an operational and development tool, not a primary
application interface.

Temporary use of Django admin during development is acceptable.

Do not treat Django admin as a long-term solution for business workflows,
data management, reporting, or user-facing functionality.

Avoid adding significant business logic, workflows, reports, dashboards,
or application behaviour to admin classes.

If a capability is valuable enough to keep, it is usually valuable enough
to implement properly within the application itself.

There is nothing more permanent than a temporary admin screen.

---

## 🧮 Type System and Trust Boundaries

Assume strict static typing (mypy and/or pyright).

Type annotations define the contract.

For internal application code:

- Trust type annotations.
- Do not generate runtime `isinstance()` checks for already-typed parameters.
- Do not add defensive validation for builtin types simply because they appear in
  a function signature.
- Do not add defensive `None` checks unless the type allows `None`.
- Use assertions only for genuine internal invariants.

Runtime validation is appropriate primarily at trust boundaries:

- HTTP requests,
- command-line arguments,
- configuration files,
- CSV imports,
- JSON parsing,
- environment variables,
- database data entering the domain layer,
- third-party integrations,
- external file formats.

At trust boundaries:

- Validate once.
- Convert data into explicit domain types.
- Prefer Django models, Pydantic models, TypedDicts, enums, value objects, or
  equivalent contracts.
- Do not propagate untrusted or loosely typed data throughout the application.

Once data has crossed a trust boundary and been validated, trust the resulting
types rather than repeatedly re-validating them throughout the application.

---

## 📦 Data Modelling

Prefer:

- explicit domain concepts,
- well-defined business entities,
- named data structures,
- clear ownership of data and state.

Avoid:

- unnecessary `Any`,
- pervasive `dict[str, Any]`,
- long-lived unstructured data,
- passing ambiguity through multiple layers.

Where practical, make invalid states difficult to represent.

Prefer stronger domain modelling over defensive validation.

Convert external data into explicit application types as early as practical.

---

## 📖 Documentation

Sphinx is the project's authoritative documentation system.

Docstrings must be written in reStructuredText (reST) so generated
documentation remains accurate, cross-referenced, and fully
interlinked.

Document public APIs and non-obvious behaviour.

Docstrings should explain:

- what the code does,
- why the code exists,
- important assumptions,
- important constraints,
- business rules that are not obvious from the implementation.

Prefer explaining intent over restating implementation details.

Do not write docstrings that merely repeat function or class names.

Good documentation explains:

- why the behaviour exists,
- what workflow depends on it,
- what would break if it were removed.

Code that is obvious from its name, signature, and implementation does
not require additional documentation.

### Django

Do not document Django admin registrations, admin configuration, admin
customisations, admin actions, or other admin code.

Custom methods added to Django model managers and querysets must be
documented.

Simple manager and queryset overrides should be self-explanatory from
their implementation. If they require extensive documentation to explain
their behaviour, reconsider the design and whether the logic belongs
elsewhere.

Use Sphinx cross-reference roles where appropriate, including
``:mod:``, ``:class:``, ``:func:``, ``:meth:``, and related reST
constructs.

Prefer references over plain-text mentions when referring to documented
modules, classes, functions, methods, exceptions, or other API
elements.

---

## 🧪 Testing Philosophy

Integration tests are the primary verification mechanism.

Business logic, workflows, user behaviour, and domain requirements
should generally be validated through integration tests.

Prefer:

- workflow tests,
- business-process tests,
- user-facing behaviour tests,
- regression tests,
- end-to-end validation of important business rules.

Avoid:

- test-per-method strategies,
- test-per-class strategies,
- coverage-driven development,
- tests that only verify implementation details,
- testing Django migrations.

Coverage percentage is not a goal.

Do not test Django migrations directly. Test the application behavior,
models, constraints, permissions, queries, or data operations that the
migration enables or changes. The Django migrations framework is already
extensively tested by the Django project.

Never alter framework configuration, third-party defaults, or application architecture
solely to satisfy a test. First question whether the test is asserting the correct
business behavior.

Tests should never assume database state. Objects can be added through:

- data migrations
- framework internals
- signals
- fixtures
- third-party applications
- provisioning logic
- future features

A test creating three users does not imply the database should contain exactly three
users.

Prefer assertions against:

- specific objects
- filtered querysets
- relationships
- observable business outcomes

### Integration Tests

Prefer testing complete workflows using real components.

Where practical, test with:

- real Django models,
- real querysets,
- real managers,
- real services,
- real database interactions.

Prefer verifying observable behaviour over internal implementation.

### Unit Tests

Unit tests require justification.

Good reasons:

- isolating a difficult failure,
- reproducing a diagnosed defect,
- testing a genuinely complex algorithm,
- reducing diagnosis time for recurring failures,
- testing shared components used by multiple workflows.

Bad reasons:

- increasing coverage,
- framework convention,
- every class should have tests,
- every method should have tests.

When fixing a bug:

1. Diagnose the issue.
2. Add or retain any useful diagnostic unit tests.
3. Add an integration-level regression test.
4. Ensure the regression test reproduces the original failure scenario.

### Test Doubles

Prefer real collaborators over mocks.

Use mocks and stubs only when interaction with external systems makes
them necessary.

Mock at system boundaries rather than between application components.

Avoid asserting implementation details such as call counts, internal
method invocations, or ORM implementation choices unless they are the
behaviour being tested.

### User Interface Testing

For the time being, UI states and transitions are not tested. Browser testing is
planned with Selenium over firefox, but the complexity of the application at this time
does not warrant the implementation effort and CI runner cycles.

---

## 🔧 Refactoring

Refactor incrementally.

Prefer small, understandable changes over large rewrites.

Before introducing abstractions:

- establish ownership,
- establish responsibilities,
- understand state flow,
- understand the business purpose of the code.

Do not pursue architectural purity.

Do not perform speculative refactoring.

Every refactoring should solve a concrete problem.

Duplication is acceptable while responsibilities are still being
discovered.

Abstract only when:

- the duplication is meaningful,
- the abstraction is easier to understand than the duplicated code,
- ownership and responsibility are already clear.

Prefer deleting complexity over introducing indirection.

### Django

Do not introduce services, managers, querysets, mixins, base classes,
or utility modules solely to eliminate small amounts of duplication.

Prefer a small amount of duplication over premature abstraction.

When duplication reflects a genuine business workflow, introduce an
explicit abstraction at the layer that owns the behaviour.

---

## 🧭 Repository Conventions

### Repository State

Before making changes, verify that the Git worktree is clean.

If the worktree contains staged, unstaged, or untracked changes:

- stop,
- report the issue,
- do not proceed unless explicitly instructed.

Do not modify files while the repository is in a dirty state unless
explicitly instructed to do so.

### Environment

Use `uv run` for Python tooling.

Do not search for, discover, or select Python interpreters manually.

Assume project tooling is configured correctly unless evidence suggests
otherwise.

- Testing: `uv run pytest tests` (django tests)
- mypy: `uv run mypy ...files...` or `uv run mypy src/django_devmail`
- Pre-commit:
    - stage files you modified / added
    - run `uv run pre-commit run`
    - use `uv run pre-commit run --files ...` to zoom in on a problem
- Prefer clear reviewable commands
- Don't chain commands using a semi-colon unless the former needs the state created by
  the latter and both commands are short and reviewable by themselves

If you need information that cannot be obtained obiding by the above rules, ask the
operator to provide the information to you.

### Validation

Validate changes using the project's configured `pre-commit` hooks.

Do not invoke individual formatters or linters directly unless diagnosing
a specific failure.

Limit validation to files modified as part of the current task.

Do not perform repository-wide validation unless explicitly requested.

#### Mypy

Targeted `mypy` validation may be performed independently when validating
typing-related changes.

Invoke `mypy` through `uv run`.

Limit type validation to files relevant to the current task unless
instructed otherwise.

### Tool Configuration

Do not modify shared development tooling configuration as part of a
task-specific change.

Examples include:

- `pyproject.toml`,
- `mypy` configuration,
- `ruff` configuration,
- `pytest` configuration,
- `pre-commit` configuration,
- CI validation settings.

Address validation failures in the code under change before considering
changes to tool configuration.

Do not weaken, disable, or reconfigure tooling merely to make validation
pass.

Changes to shared tooling configuration require a rationale that:

- explains the project-wide problem being solved,
- justifies why a global change is preferable to a local code change,
- describes the impact on existing and future contributors.

### Commit Messages

When asked to provide a commit message:

- Use Conventional Commits.
- Prefer including an issue reference when known.
- Use a subject line of at most 52 characters.
- Leave one blank line after the subject.
- Wrap body lines at 72 characters.
- Focus primarily on why the change was made rather than what changed.
- Include implementation details only when necessary to explain the
  rationale.

End the commit message with:

```text
Co-authored-by: Copilot/<model_name> <model_version>@<credits_used>C
```

---

## ✅ Copilot Review Checklist

Before proposing changes, verify:

- [ ] Ownership and responsibilities are clear.
- [ ] Business intent is preserved or improved.
- [ ] Type annotations are respected as contracts.
- [ ] Trust boundaries are explicit.
- [ ] Data flow remains understandable.
- [ ] Domain modelling remains explicit.
- [ ] New abstractions have clear justification.
- [ ] SOLID is being applied to improve maintainability, not as an end in itself.
- [ ] Business workflows remain explicit and discoverable.
- [ ] Significant behaviour is not hidden behind framework hooks.
- [ ] The solution is simpler than the alternatives considered.

---

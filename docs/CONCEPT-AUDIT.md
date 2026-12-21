# ResearchFlow construction acceptance audit
Baseline: modifiededition/research-agent @ 7a2f4efd35c4841c7c8ef30536ed313e93373fa3.
The original agent uses Gemini, Tavily, arXiv, HTML, PDF and Jina. Existing prompts,
function declarations and CLI/UI are retained. This is an extension, not a rewrite.

| Requirement | Concrete evidence | Status |
|---|---|---|
| UML, architecture | class-model.dot/png, runtime-flow.dot/png, sequence.dot/png | Local |
| Static checking | type hints, mypy on 3 new modules, compileall | Local pass |
| Test-first and partitions | tests/test_baseline_regressions.py; tests/test_audit_regressions.py; baseline-before.txt and audit-before.txt | Local pass after changes |
| Blackbox and whitebox | tests/test_construction.py and test_extended_verification.py; deliberate invariant corruption | Local pass |
| Contracts | docstrings and explicit ValueError; main, utils, domain, policy, concurrent_tools | Python equivalent; some original public adapters have concise contracts |
| Immutability and exposure | frozen records, nested MappingProxyType, tuple copies; snapshot() | Local pass |
| Recursion | Topic.route DFS on actual research-angle tree; nested and absent node tests | Local pass |
| ADT AF/RI | EvidenceLedger and Topic; _check_rep with asserts, RLock, snapshots | Local pass |
| Grammar and generated parser | ResearchFlowRules.g4, generated Python lexer/parser/visitor | Local pass |
| Traversal and AST | AstVisitor, Rule, PolicyEngine, Diagnostics, load_policy | Local pass |
| Error recovery | CLI --check-policy / --policy; invalid input nonzero exit before config; valid subsequent parse | Local pass |
| Concurrent execution | execute_batch with actual tool registry, Queue, ThreadPoolExecutor; immutable result | Local pass |
| Shared-memory and race proof | EvidenceLedger and Config lock, deterministic worker order; barrier/stress tests | Local pass; proof scoped to these objects |
| DSL code as data | ten rules, user-configurable script, real telemetry, stage-specific action dispatch, trace | Local pass |
| Git history | upstream preserved, feature/python-construction, bugfix/adapter-boundaries fast-forward, actual commits | Local; GitHub PR pending |
| Live demonstration and viva | commands in README, trace, tests, report | Real API and hosted CI remain unverified |
| Solo peer review | local review in REVIEW.md; no false peer approval | Instructor acceptance / external review pending |
| Language | Python docstrings, _check_rep, Python thread primitives replace Java-specific wording | Instructor confirmation required |

## Review-driven defects
The initial 3 baseline tests fail against upstream. The later audit specified 11
regression checks; 10 failed/errored against the previous integration and one
nested DFS test already passed. Fixes: mixed Gemini parts, preserving call ID and
signature, JSON object schema, empty protocol input, invalid rule members, scalar
collection rejection, placeholder credential validation, locked singleton,
configurable policy execution, and CLI syntax rejection before API setup.
Additional tests cover corrupt RI, recursive event copies, action order, tool
argument copying, custom policy propagation, arXiv XML, PDF, HTML/Jina fallback and
URL dispatch. Combined statement/branch coverage is 79% excluding generated ANTLR
and the Streamlit UI. Tests are offline, no live external API claims.

## Concurrency proof scope
Every normal ledger mutation and snapshot executes under the same RLock. Each
critical section is linearizable at its mutation or snapshot point. Validation
and copying precede writes. The configuration factory holds its class lock across
check/create/publish. Each tool worker owns its copied arguments; its sole
communication is an immutable completion in a private Queue. The coordinator
joins futures before draining and sorts by index, so model responses preserve
protocol order independently of completion order. All policy workers only read
a frozen AST and telemetry. No lock is held while performing network operations
except configuration initialization (which reads local settings). Tests support,
but cannot prove, general race freedom for arbitrary callbacks or external APIs.

## Limits and reproducibility
Default mode still uses the original model and tools, but source retention,
deduplication, second reflection, retry, malformed response validation and
limitation labeling intentionally change some behavior. Strict mode is opt-in.
Characterization compares controlled endpoint sequence and report, not universal
equivalence. Source URL validation is structural, not proof of truth or source
provenance. The original fetcher is not hardened for public multi-tenant hosting;
use trusted/local operation, not arbitrary untrusted URL fetches. No live API
keys, real external result, hosted PR/CI or peer review have been obtained.
Use Python 3.13+ as upstream specifies; local tests executed on Python 3.12.16.
The pip installation path is maintained; upstream uv.lock may be stale.

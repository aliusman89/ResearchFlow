# ResearchFlow: Software Construction applied to the original AI agent

Baseline: https://github.com/modifiededition/research-agent at 7a2f4efd35c4841c7c8ef30536ed313e93373fa3.
The original CLI, Streamlit UI, Gemini prompts and actual Tavily, arXiv, webpage/PDF/Jina tools remain in use. This is not a simulated replacement. The repo did not contain a declared license; use the original checkout and change series, and follow instructor/upstream permission requirements for public redistribution.

## Original architecture and improvements
- main.py: original phase functions remain; run_worklow now drives the actual phases from ResearchRule decisions, retains all sources across reflection rounds, and loops within an explicit budget. The misspelled legacy entry point is retained; run_workflow is an alias.
- utils.py: original Gemini HTTP functions and tool declarations are retained; private history, finite iteration, parallel tool batches, paired responses and caller-thread events. Malformed tool results reject safely. Actual HTTP calls are preserved.
- events.py: frozen DTOs and recursive defensive copies; Streamlit callback accepts the new mapping.
- tools.py and config.py: real API calls, HTTP status checks/timeouts, environment loading and positive iteration validation. No secrets committed.
- researchflow/: new typed domain ADTs, ANTLR Python target and policy evaluator. Ten original rule names and thresholds retained.
- Standard mode retains the original UI and maximum two research rounds. Insufficient or too few sources now cause bounded extra research or visible limitation. Strict CLI mode requires 3 structurally valid unique URLs, sufficient reflection, and explicit human approval; at most 4 rounds. URL syntax validation does not establish factual accuracy. A custom script cannot waive strict readiness checks.
- Java is not used at runtime. The ANTLR Java generator is a build-time tool only; generated Python files are included. Python 3.13 is the upstream requirement; local tests used Python 3.12.16. Use pip requirements (the original uv.lock may need regeneration for pyproject dependencies).

## Week-by-week traceability
| Week | Concept | Actual implementation / evidence |
|---|---|---|
| 1 | Design, modelling, UML | docs/class-model.png and runtime-flow.png; workflow, policy, ADT and command dispatch |
| 2 | Static checking, test-first, partitions, black/white box, validation | strict mypy on 3 construction modules; test_baseline_regressions.py committed and run before fixes; test_construction.py uses partitions and adversarial internals |
| 3 | Unit tests, code review, Git/SVN | unittest suites; actual upstream history and feature commits; git review diff; SVN alternative centralized VCS; hosted peer review not performed |
| 4 | Preconditions, postconditions, declarative contracts | Python docstrings in main.py, utils.py, researchflow/domain.py, policy.py, concurrent_tools.py; documented raises; no Java Javadoc because Python requested |
| 5 | Assertions, debugging and bug localization | private _check_rep and assertions; baseline-before.txt shows three real failures |
| 6 | Mutability, contracts | frozen Telemetry, Topic, Rule, ToolResult, PhaseEvent and ToolCallEvent; recursive copying and private history; locked mutable ledger |
| 7 | Recursive routing | Topic.route uses strictly smaller child subtree; matching/root and exhausted children base cases. Used in original phase_3_fn. O(n) visits, O(h) stack, path-copy overhead O(h²) |
| 8 | Reproduce, localize, resolve | lost first-round URLs (main.py), nested argument alias (events.py), extra model request on limit (utils.py); before and after regression logs |
| 9 | Midterm break | No implementation |
| 10 | ADTs, abstraction | EvidenceLedger ordered unique evidence plus summaries and angles; Topic tree |
| 11 | AF, RI, checkRep, rep exposure | EvidenceLedger: AF ordered distinct URLs and accumulated evidence; RI valid URLs, nonblank summaries/angles; lock covers invariant checks and mutation. Topic: finite immutable tree and nonblank names; checkRep normal boundaries; tests |
| 12 | Recursive data types, regex, grammars | Topic contains tuple[Topic,...]; Rule validates lexical identifiers with regex; ResearchFlowRules.g4 |
| 13 | ANTLR generation | ANTLR 4.13.2 generates Python lexer/parser/visitor; generated files included |
| 14 | Visitor, AST, syntax errors | AstVisitor builds frozen Rule records; Diagnostics collects line/column; parse_script rejects empty, malformed, duplicate and invalid semantic policies; recovery on later parse |
| 15 | Shared memory and message passing | Tool batch uses ThreadPoolExecutor + Queue + immutable ToolResult, and EvidenceLedger RLock. Policy evaluation is concurrent over immutable state and results retain rule order. Actual UI dispatch on coordinator thread. Stress and barrier tests |
| 16 | Little languages / code as data / team Git | external 10-rule script, ANTLR AST, actions dynamically selected at actual workflow sites; feature branch and commits; hosted PR / reviewer or waiver pending |

## The ten rules and their real effect
- minimum_sources -> search_more: more actual research via phase 3 and model re-planning if count low and budget remains.
- maximum_attempts -> stop_research: bounded rounds; strict mode reaches original >3 stop threshold; standard mode retains two-round cap.
- clarification_required -> ask_user: existing CLI / Streamlit clarification.
- research_not_sufficient -> continue_research: original Gemini reflection triggers phase 3.
- too_many_angles -> limit_angles: caps real model plan.
- tool_failure -> retry_tool: retry original failed function once.
- empty_search -> change_query: sends actionable empty-result feedback to original model tool protocol.
- invalid_source -> reject_source: reject malformed URL, not pretend factual verification.
- human_review -> request_review: strict CLI explicit operator approval, standard mode has no added final approval.
- report_ready -> generate_report: actual phase_5_fn invokes Gemini; strict readiness check cannot be bypassed by policy.

## Verification and remaining evidence
Run python -m unittest discover -s tests -v and python -m mypy --strict --follow-imports=silent --ignore-missing-imports researchflow/domain.py researchflow/policy.py researchflow/concurrent_tools.py. docs/verification.txt, static-check.txt, coverage.txt contain local results; characterization-before.json and characterization-after.json compare original vs modified ordinary path with deterministic external transport responses. Mocks are not live AI evidence.
No API credentials were supplied; no real external Gemini/Tavily or Streamlit browser run is claimed. Upstream behavior is preserved on ordinary tested path, not bitwise report equality for live nondeterministic model calls. Strict-mode gating, retries, validation and duplicate source elimination are intentional behavior changes. Actual hosted CI, PR reviews or instructor solo waiver, and laptop screenshots remain required. Python docstrings are equivalents to Javadoc; confirm language substitution with instructor. No peer review or hosted run has been fabricated.

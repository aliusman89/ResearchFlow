# Construction change review (individual)

Review scope: original upstream baseline 7a2f4ef compared with feature/python-construction. This is a local implementation review, not a peer approval.

- Original prompts.py and function_declarations.py are unchanged. Original CLI and Streamlit launch paths remain; default run_worklow signature remains compatible.
- Check-then-act on shared evidence occurs while holding a single RLock. No worker waits under that lock. Policy workers read frozen state and aggregate decisions deterministically. Tool workers use a local queue; caller awaits futures, then drains completion messages and updates protocol/UI on caller thread.
- Real tool execution has bounded iterations, per-request HTTP timeout and single retry for reported tool failure. Unknown calls receive an error instead of a missing protocol response. Queue completion order is reindexed to maintain the original model tool-call order.
- Recursion terminates since each child subtree is smaller in a finite tree. Normal boundary assertions are not substitutes for external input validation.
- ANTLR diagnostics include line/column for syntax errors; semantic validation is enforced independently. The grammar is a little language, not general Python eval.
- Standard mode intentionally retains two-round budget and original interface, but source deduplication, failure handling and insufficient-evidence notes differ from baseline. Strict mode is an additional opt-in feature. The original agent may still produce unverified claims: URL validation checks form only. The upstream fetcher may need further production hardening before public hosting.
- Scope of static checking: three new typed construction modules, not all preexisting untyped code. Coverage excludes generated ANTLR code and the untested Streamlit UI; see actual combined statement/branch result. No guarantee of zero defects.
- Original Git history is preserved. Actual branch commits are available through the supplied format-patch series. Submit a real GitHub PR and obtain instructor-approved solo review arrangement or actual review. Do not claim the local review is peer review.

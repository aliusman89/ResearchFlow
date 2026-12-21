"""ResearchRule parser, immutable AST and concurrent policy evaluation."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable
import logging
import operator
import re

from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener

from .domain import Telemetry
from .generated.ResearchFlowRulesLexer import ResearchFlowRulesLexer
from .generated.ResearchFlowRulesParser import ResearchFlowRulesParser
from .generated.ResearchFlowRulesVisitor import ResearchFlowRulesVisitor

NUMERIC = frozenset({"sources_count", "research_attempts", "research_angles"})
FLAGS = frozenset({"needs_clarification", "research_sufficient", "tool_failed",
                   "search_results_empty", "source_valid", "human_approved", "report_ready"})
ACTIONS = frozenset({"search_more", "stop_research", "ask_user", "continue_research",
                     "limit_angles", "retry_tool", "change_query", "reject_source",
                     "request_review", "generate_report"})
OPS: dict[str, Callable[[int | bool, int | bool], bool]] = {
    "<": operator.lt, ">": operator.gt, "<=": operator.le, ">=": operator.ge,
    "==": operator.eq, "!=": operator.ne,
}


class PolicySyntaxError(ValueError):
    """A complete script could not be safely parsed."""


@dataclass(frozen=True, slots=True)
class Rule:
    """Immutable AST. RI: allowlisted names, operators, field/literal types."""
    name: str
    field: str
    op: str
    literal: int | bool
    action: str

    def __post_init__(self) -> None:
        """Reject malformed identifiers, illegal operations and mismatched types."""
        if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", self.name):
            raise PolicySyntaxError("Invalid rule identifier")
        if self.action not in ACTIONS or self.op not in OPS:
            raise PolicySyntaxError("Unknown action or operator")
        if self.field in NUMERIC:
            if type(self.literal) is not int or self.literal < 0:
                raise PolicySyntaxError("Expected nonnegative integer")
        elif self.field in FLAGS:
            if type(self.literal) is not bool or self.op not in {"==", "!="}:
                raise PolicySyntaxError("Expected Boolean equality predicate")
        else:
            raise PolicySyntaxError("Unknown field")

    def matches(self, state: Telemetry) -> bool:
        """Return predicate truth for a typed state; do not mutate it."""
        return OPS[self.op](state.value(self.field), self.literal)


class Diagnostics(ErrorListener):  # type: ignore[misc]
    """Collect lexer/parser diagnostics; reject partial scripts."""
    def __init__(self) -> None:
        self.errors: list[str] = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):  # type: ignore[no-untyped-def]
        """Record the exact input location of a syntax problem."""
        self.errors.append(f"{line}:{column}: {msg}")


class AstVisitor(ResearchFlowRulesVisitor):
    """Translate the generated parse tree into the application AST."""
    def visitRuleDecl(self, ctx):  # type: ignore[no-untyped-def]
        """Construct an immutable, semantically validated rule for a declaration."""
        raw = ctx.literal().getText()
        literal = (raw == "true") if raw in {"true", "false"} else int(raw)
        return Rule(ctx.ID(0).getText(), ctx.ID(1).getText(), ctx.OP().getText(),
                    literal, ctx.ID(2).getText())


def parse_script(script: str) -> tuple[Rule, ...]:
    """Requires a string; returns a nonempty, unique-name AST or PolicySyntaxError."""
    if not isinstance(script, str):
        raise PolicySyntaxError("Expected rule text")
    errors = Diagnostics()
    lexer = ResearchFlowRulesLexer(InputStream(script))
    lexer.removeErrorListeners()
    lexer.addErrorListener(errors)
    parser = ResearchFlowRulesParser(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(errors)
    tree = parser.script()  # type: ignore[no-untyped-call]
    if errors.errors:
        raise PolicySyntaxError("; ".join(errors.errors))
    try:
        rules = tuple(AstVisitor().visit(item) for item in tree.ruleDecl())
    except (ValueError, TypeError) as exc:
        raise PolicySyntaxError(str(exc)) from exc
    if not rules or len({rule.name for rule in rules}) != len(rules):
        raise PolicySyntaxError("Empty or duplicate rule names")
    return rules


@dataclass(frozen=True, slots=True)
class PolicyEngine:
    """Immutable executable code-as-data; workers only read immutable telemetry."""
    rules: tuple[Rule, ...]

    def __post_init__(self) -> None:
        """Copy rule list; reject empty script or duplicate names."""
        object.__setattr__(self, "rules", tuple(self.rules))
        if not self.rules or not all(isinstance(r, Rule) for r in self.rules) or len({r.name for r in self.rules}) != len(self.rules):
            raise PolicySyntaxError("Invalid policy list")

    def actions(self, state: Telemetry, allowed: frozenset[str] = ACTIONS) -> tuple[str, ...]:
        """Evaluate rules concurrently; return matching stage actions in file order."""
        with ThreadPoolExecutor(max_workers=4) as pool:
            matches = tuple(pool.map(lambda r: r.matches(state), self.rules))
        actions = tuple(dict.fromkeys(r.action for r, matched in zip(self.rules, matches)
                                      if matched and r.action in allowed))
        if actions:
            logging.getLogger("researchflow.policy").debug("Telemetry=%s actions=%s", state, actions)
        return actions


@lru_cache(maxsize=1)
def default_policy() -> PolicyEngine:
    """Load the ten-rule grammar-validated script; propagate invalid scripts."""
    path = Path(__file__).with_name("rules") / "research_rules.rr"
    return PolicyEngine(parse_script(path.read_text(encoding="utf-8")))


def load_policy(path: Path) -> PolicyEngine:
    """Read a UTF-8 script and return its validated engine; raise on invalid input."""
    return PolicyEngine(parse_script(path.read_text(encoding="utf-8")))

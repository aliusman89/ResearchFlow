# Generated from researchflow/grammar/ResearchFlowRules.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .ResearchFlowRulesParser import ResearchFlowRulesParser
else:
    from ResearchFlowRulesParser import ResearchFlowRulesParser

# This class defines a complete generic visitor for a parse tree produced by ResearchFlowRulesParser.

class ResearchFlowRulesVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by ResearchFlowRulesParser#script.
    def visitScript(self, ctx:ResearchFlowRulesParser.ScriptContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ResearchFlowRulesParser#ruleDecl.
    def visitRuleDecl(self, ctx:ResearchFlowRulesParser.RuleDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by ResearchFlowRulesParser#literal.
    def visitLiteral(self, ctx:ResearchFlowRulesParser.LiteralContext):
        return self.visitChildren(ctx)



del ResearchFlowRulesParser
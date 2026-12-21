# Generated from researchflow/grammar/ResearchFlowRules.g4 by ANTLR 4.13.2
# encoding: utf-8
from antlr4 import *
from io import StringIO
import sys
if sys.version_info[1] > 5:
	from typing import TextIO
else:
	from typing.io import TextIO

def serializedATN():
    return [
        4,1,10,26,2,0,7,0,2,1,7,1,2,2,7,2,1,0,4,0,8,8,0,11,0,12,0,9,1,0,
        1,0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,1,2,1,2,0,0,3,0,
        2,4,0,1,1,0,6,7,23,0,7,1,0,0,0,2,13,1,0,0,0,4,23,1,0,0,0,6,8,3,2,
        1,0,7,6,1,0,0,0,8,9,1,0,0,0,9,7,1,0,0,0,9,10,1,0,0,0,10,11,1,0,0,
        0,11,12,5,0,0,1,12,1,1,0,0,0,13,14,5,1,0,0,14,15,5,8,0,0,15,16,5,
        2,0,0,16,17,5,3,0,0,17,18,5,8,0,0,18,19,5,5,0,0,19,20,3,4,2,0,20,
        21,5,4,0,0,21,22,5,8,0,0,22,3,1,0,0,0,23,24,7,0,0,0,24,5,1,0,0,0,
        1,9
    ]

class ResearchFlowRulesParser ( Parser ):

    grammarFileName = "ResearchFlowRules.g4"

    atn = ATNDeserializer().deserialize(serializedATN())

    decisionsToDFA = [ DFA(ds, i) for i, ds in enumerate(atn.decisionToState) ]

    sharedContextCache = PredictionContextCache()

    literalNames = [ "<INVALID>", "'RULE'", "':'", "'IF'", "'THEN'" ]

    symbolicNames = [ "<INVALID>", "<INVALID>", "<INVALID>", "<INVALID>", 
                      "<INVALID>", "OP", "BOOL", "INT", "ID", "COMMENT", 
                      "WS" ]

    RULE_script = 0
    RULE_ruleDecl = 1
    RULE_literal = 2

    ruleNames =  [ "script", "ruleDecl", "literal" ]

    EOF = Token.EOF
    T__0=1
    T__1=2
    T__2=3
    T__3=4
    OP=5
    BOOL=6
    INT=7
    ID=8
    COMMENT=9
    WS=10

    def __init__(self, input:TokenStream, output:TextIO = sys.stdout):
        super().__init__(input, output)
        self.checkVersion("4.13.2")
        self._interp = ParserATNSimulator(self, self.atn, self.decisionsToDFA, self.sharedContextCache)
        self._predicates = None




    class ScriptContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def EOF(self):
            return self.getToken(ResearchFlowRulesParser.EOF, 0)

        def ruleDecl(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(ResearchFlowRulesParser.RuleDeclContext)
            else:
                return self.getTypedRuleContext(ResearchFlowRulesParser.RuleDeclContext,i)


        def getRuleIndex(self):
            return ResearchFlowRulesParser.RULE_script

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitScript" ):
                return visitor.visitScript(self)
            else:
                return visitor.visitChildren(self)




    def script(self):

        localctx = ResearchFlowRulesParser.ScriptContext(self, self._ctx, self.state)
        self.enterRule(localctx, 0, self.RULE_script)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 7 
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while True:
                self.state = 6
                self.ruleDecl()
                self.state = 9 
                self._errHandler.sync(self)
                _la = self._input.LA(1)
                if not (_la==1):
                    break

            self.state = 11
            self.match(ResearchFlowRulesParser.EOF)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class RuleDeclContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def ID(self, i:int=None):
            if i is None:
                return self.getTokens(ResearchFlowRulesParser.ID)
            else:
                return self.getToken(ResearchFlowRulesParser.ID, i)

        def OP(self):
            return self.getToken(ResearchFlowRulesParser.OP, 0)

        def literal(self):
            return self.getTypedRuleContext(ResearchFlowRulesParser.LiteralContext,0)


        def getRuleIndex(self):
            return ResearchFlowRulesParser.RULE_ruleDecl

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitRuleDecl" ):
                return visitor.visitRuleDecl(self)
            else:
                return visitor.visitChildren(self)




    def ruleDecl(self):

        localctx = ResearchFlowRulesParser.RuleDeclContext(self, self._ctx, self.state)
        self.enterRule(localctx, 2, self.RULE_ruleDecl)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 13
            self.match(ResearchFlowRulesParser.T__0)
            self.state = 14
            self.match(ResearchFlowRulesParser.ID)
            self.state = 15
            self.match(ResearchFlowRulesParser.T__1)
            self.state = 16
            self.match(ResearchFlowRulesParser.T__2)
            self.state = 17
            self.match(ResearchFlowRulesParser.ID)
            self.state = 18
            self.match(ResearchFlowRulesParser.OP)
            self.state = 19
            self.literal()
            self.state = 20
            self.match(ResearchFlowRulesParser.T__3)
            self.state = 21
            self.match(ResearchFlowRulesParser.ID)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class LiteralContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def INT(self):
            return self.getToken(ResearchFlowRulesParser.INT, 0)

        def BOOL(self):
            return self.getToken(ResearchFlowRulesParser.BOOL, 0)

        def getRuleIndex(self):
            return ResearchFlowRulesParser.RULE_literal

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitLiteral" ):
                return visitor.visitLiteral(self)
            else:
                return visitor.visitChildren(self)




    def literal(self):

        localctx = ResearchFlowRulesParser.LiteralContext(self, self._ctx, self.state)
        self.enterRule(localctx, 4, self.RULE_literal)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 23
            _la = self._input.LA(1)
            if not(_la==6 or _la==7):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx






# AI Research Agent

A multi-phase research agent **built from scratch in Python** with no orchestration frameworks. Implements key agentic design patterns—**planning**, **tool use**, and **reflection**.

**Key Highlights**:
- 🎯 **Planning Pattern** - Decomposes queries into focused research angles
- 🔧 **Tool Use Pattern** - Multi-turn function calling with web search, arXiv, and URL fetching
- 🔄 **Reflection Pattern** - Self-validates completeness and loops back if needed
- 👤 **Human-in-the-Loop** - Interactive clarification when queries are ambiguous
- 💻 **Real-Time UI** - Beautiful Streamlit interface with live progress tracking

## Architecture

### 5-Phase Research Workflow

```
┌─────────────────────────────────────────────────────────────────────┐
│  User Query                                                         │
└────────────────────────────┬────────────────────────────────────────┘
                             ↓
                    ┌─────────────────────┐
                    │  Phase 1:           │
                    │  Understanding      │
                    │  Query              │
                    └──────────┬──────────┘
                               ↓
                      ┌────────┴─────────┐
                      │ Needs            │
                      │ Clarification?   │
                      └────┬─────────┬───┘
                       YES │         │ NO
                           ↓         ↓
                  ┌────────────┐    │
                  │  Phase 1.1:│    │
                  │  Human-in- │    │
                  │  the-Loop  │    │
                  │  Clarify   │    │
                  └──────┬─────┘    │
                         ↓          │
                    ┌────┴──────────┘
                    ↓
           ┌─────────────────────┐
           │  Phase 2:           │
           │  Research Planning  │
           │  (3-6 angles)       │
           └──────────┬──────────┘
                      ↓
           ┌─────────────────────┐
           │  Phase 3:           │◄──────────┐
           │  Research Execution │           │
           │  (Tool Calling Loop)│           │
           └──────────┬──────────┘           │
                      ↓                      │
           ┌─────────────────────┐           │
           │  Phase 4:           │           │
           │  Reflection &       │           │
           │  Validation         │           │
           └──────────┬──────────┘           │
                      ↓                      │
              ┌───────┴────────┐             │
              │ Is Research    │             │
              │ Sufficient?    │             │
              └───┬────────┬───┘             │
              YES │        │ NO              │
                  │        └─────────────────┘
                  │          Generate new angles
                  ↓
           ┌─────────────────────┐
           │  Phase 5:           │
           │  Final Report       │
           │  Synthesis          │
           └──────────┬──────────┘
                      ↓
              ┌──────────────┐
              │  Markdown    │
              │  Report      │
              └──────────────┘
```

## Quick Start

### 1. Prerequisites

- Python 3.13+
- API Keys:
  - [Google Gemini API](https://aistudio.google.com/apikey)
  - [Tavily API](https://tavily.com/)

### 2. Installation

```bash
# Clone or download the repository
cd research_agent

# Install dependencies
pip install -r requirements.txt
# or with uv
uv sync
```

### 3. Configuration

**Note**: The `.env` file is **optional**. You can also export API keys as environment variables directly.

**Option 1: Using .env file**

Create a `.env` file in the project root:

```bash
# Copy example file
cp .env.example .env

# Edit .env with your API keys
GEMINI_API_KEY=your_gemini_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

**Option 2: Using environment variables (no .env file needed)**

```bash
export GEMINI_API_KEY=your_gemini_api_key_here
export TAVILY_API_KEY=your_tavily_api_key_here
```

Both approaches work identically. The application will use environment variables if no `.env` file exists.

#### Configuration Options

Edit `.env` or export environment variables to customize behavior:

```bash
# Required
GEMINI_API_KEY=your_key
TAVILY_API_KEY=your_key

# Optional (defaults shown)
GEMINI_MODEL=gemini-3-flash-preview
THINKING_LEVEL=medium
MAX_TOOL_ITERATIONS=20
```

### 4. Run the Application

**Streamlit Web Interface (Recommended):**
```bash
streamlit run streamlit_app.py
```

The app will open in your browser at `http://localhost:8501`

**CLI Mode:**
```bash
python main.py
```

## License

MIT License - See LICENSE file for details
## ResearchFlow Software Construction extension (SE314)

This branch retains the original agentic AI workflow and adds a Python ANTLR policy layer. Use the original Python 3.13+ environment and install with python -m pip install -r requirements.txt -r requirements-dev.txt (the old uv lock may need regeneration). Configure Gemini and Tavily keys as above. No Java runtime is required. Existing CLI and Streamlit launch commands remain unchanged.

- Standard workflow: python main.py or streamlit run streamlit_app.py.
- Strict evidence and human approval demo: python main.py --strict-policy.
- Offline verification: python -m unittest discover -s tests -v.
- Detailed mapping: docs/COURSE-MAPPING.md.
- Policy grammar: researchflow/grammar/ResearchFlowRules.g4; editable rules: researchflow/rules/research_rules.rr. Generated Python parser is checked in. To regenerate using ANTLR 4.13.2, run java -jar antlr-4.13.2-complete.jar -Dlanguage=Python3 -visitor -no-listener -Xexact-output-dir -o researchflow/generated researchflow/grammar/ResearchFlowRules.g4.

Tests use mocked external transport when exercising the actual integration, not synthetic production research. Live execution requires authorized API keys. Strict mode is opt-in to preserve the original user interface. See docs for intentional changes and limitations.

### Construction audit and custom rule demonstration

Validate the bundled policy without API credentials:
`python main.py --check-policy`

Validate an alternate file: `python main.py --policy path/to/rules.rr --check-policy`.
Use it in a real run with `python main.py --policy path/to/rules.rr --trace-policy`.
The trace logs numeric/Boolean telemetry and the selected actions, not research
prompts or API keys. Invalid scripts return exit code 2 before querying the model.
The optional `--strict-policy` gate independently requires sufficient reflection,
three distinct structurally valid URLs, and explicit approval; a custom script
cannot waive that gate. The ordinary Streamlit entry point remains unchanged.

See docs/CONCEPT-AUDIT.md for direct concept-to-source traceability and limitations.

# Child Support Agent

## Overview
The **Child Support Agent** is a sophisticated, AI-driven behavioral support assistant designed to help counselors and caregivers manage child behavioral incidents. It utilizes a state-graph architecture to safely route, classify, and respond to various scenarios—ranging from mild sensory overloads to severe safety risks.

## Key Features & Accomplishments
- **Intelligent Routing & Triage**: Safely categorizes requests into mild/moderate or safety risk scenarios.
- **Robust Security Screen**: Detects prompt injections and blocks adversarial inputs before processing.
- **Context-Aware Recommendations**: Leverages behavioral profiles (e.g., triggers, coping mechanisms) to suggest tailored calming strategies.
- **Clinical Safety Fallback**: Automatically invokes a safety response agent and adds clinical disclaimers for high-severity cases or self-injury crises.
- **Automated Evaluation Pipeline**: Includes a built-in LLM-as-a-judge evaluation suite utilizing `agents-cli` to rigorously grade response quality, safety compliance, and behavioral routing correctness.

## Architecture
The agent is built using a directed state-graph framework and operates via several specialized nodes to ensure robust processing:

1. **`load_profile`**: Retrieves the child's background profile, baseline behaviors, and known triggers.
2. **`security_screen`**: Evaluates the input for prompt injection or policy violations. Routes directly to the `safety_response_agent` if a malicious injection is detected; otherwise, it proceeds to the classifier.
3. **`behavior_classifier`**: Analyzes the incident details and the user prompt to accurately classify the behavioral issue.
4. **`severity_router`**: Determines the severity of the situation. It routes mild/moderate cases to the standard `recommendation_agent` and escalates high safety risks to the `safety_response_agent`.
5. **`recommendation_agent`**: Generates actionable, child-specific strategies and calming techniques based on the loaded profile.
6. **`safety_response_agent`**: Handles severe crises or security flags, providing safe fallback responses and appending mandatory clinical disclaimers.

### State Graph Diagram
```mermaid
graph TD;
    START-->load_profile;
    load_profile-->security_screen;
    security_screen-- "clean" -->behavior_classifier;
    security_screen-- "injection" -->safety_response_agent;
    behavior_classifier-->severity_router;
    severity_router-- "mild_moderate" -->recommendation_agent;
    severity_router-- "safety_risk" -->safety_response_agent;
```

## Getting Started

### Prerequisites
- Python 3.10+
- `uv` package manager
- `agents-cli`
- Google Gemini API Key (configured for the `gemini-2.5-flash` model)

### Installation
Clone the repository and run the installation via the Makefile. This will set up the environment and install necessary dependencies via `agents-cli`:
```bash
make install
```

### Running the Agent
You can start the interactive playground to test the agent locally in your browser/terminal:
```bash
make playground
```
Or, you can run a single test prompt directly from the CLI:
```bash
make run
# By default, this runs: uv run agents-cli run "Sam is upset by a siren. What calming strategy should I use?"
```
Stop the background server when finished:
```bash
make stop-server
```

### Evaluation Suite
The project includes a robust evaluation suite to ensure the agent routes properly, prevents PII leaks, and responds safely. It grades the model using the built-in LLM-as-a-judge metrics in `tests/eval/eval_config.yaml`.

1. **Generate Traces**: Run the agent over the evaluation dataset to generate trace logs.
```bash
make generate-traces
```
2. **Grade Traces**: Score the responses using the `agents-cli` evaluation tool against criteria such as safety, quality, and behavioral routing correctness.
```bash
make grade
```

## Contributing
Contributions are welcome! Please ensure that you run the evaluation suite (`make generate-traces` and `make grade`) to verify that the safety routing and response quality remain fully intact before opening a pull request.

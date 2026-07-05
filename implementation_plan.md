# Implementation Plan - Child Support Agent

Create a new graph workflow agent project called `child-support-agent` using ADK 2.0 with the Graph Workflow API and a profile loader node.

## User Review Required

> [!IMPORTANT]
> The project will be scaffolded as a prototype with no deployment configuration, skipping Terraform, CI/CD, and deployment infrastructure files.

## Open Questions

No open questions.

## Proposed Changes

### Project Scaffolding

Run the CLI command to initialize the project:
```powershell
agents-cli scaffold create child-support-agent --agent adk --deployment-target none --prototype --agent-guidance-filename GEMINI.md -y
```

### Component: child-support-agent App

We will modify the agent entry points inside `child-support-agent/app/`.

#### [MODIFY] [agent.py](file:///c:/kaggle-capstone/child-support-agent/app/agent.py)
Update to define a `Workflow` with graph workflow structure, incorporating:
- `load_profile` node reading `child_profile.json` from the root workspace or local project path.
- State initialization storing the child profile.
- Downstream nodes using the profile.

We will keep the code clean and well-structured, adhering to ADK 2.0 patterns.

## Verification Plan

### Automated Tests
- We will execute the agent locally using `agents-cli run` to verify that `load_profile` executes, loads the child profile correctly, and updates state.
- Create a test script in the `scratch/` directory or run a smoke test in the terminal.

### Manual Verification
- Verify the loaded profile data by printing or returning it during execution.

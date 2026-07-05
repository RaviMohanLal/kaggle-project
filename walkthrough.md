# Walkthrough - Child Support Agent

Successfully created and verified the `child-support-agent` project using ADK 2.0 with the Graph Workflow API.

## Changes Made

### 1. Project Scaffolding
Scaffolded the project in `child-support-agent/` as a prototype with no deployment configuration, skipping Terraform, CI/CD, and deployment infrastructure files.
- Command run: `agents-cli scaffold create child-support-agent --agent adk --deployment-target none --prototype --agent-guidance-filename GEMINI.md -y`

### 2. Graph Workflow Implementation in [agent.py](file:///c:/kaggle-capstone/child-support-agent/app/agent.py)
Implemented the graph workflow using the ADK 2.0 Graph Workflow API:
- **`load_profile` Node**: A function node that reads the `child_profile.json` file from disk (checking multiple fallback directories including the workspace root) and updates the workflow state with `child_profile` data.
- **`router_node` Node**: A function node that matches keywords in the user query and routes to the appropriate child support agent.
- **`LlmAgent` Nodes**:
  - `calming_agent`: Provides calming strategies using the child profile and situation details.
  - `engagement_agent`: Suggests play or engagement strategies based on the child's likes.
  - `default_agent`: Fallback agent that provides general child support guidance.
- **Dict-Based Routing**: Wired using a routing map dict in the edges definition:
  ```python
  root_agent = Workflow(
      name="child_support_agent",
      edges=[
          ('START', load_profile),
          (load_profile, router_node),
          (router_node, {
              "calming": calming_agent,
              "engagement": engagement_agent,
              "__DEFAULT__": default_agent,
          })
      ]
  )
  ```

## Verification & Testing

Tested the workflow using `agents-cli run` under various query scenarios:

### Test Case 1: Calming Route
- **Query**: `"Sam is upset by a siren. What calming strategy should I use?"`
- **Result**: Correctly routed to `calming_agent`. Emitted advice referring to Sam's triggers ("loud noises"), dislikes, and past successful strategies ("weighted blanket", "hum or play his specific lullaby", "spinning toy or dinosaur figure").

### Test Case 2: Engagement Route
- **Query**: `"Sam is happy and wants to play. What toys should we get out?"`
- **Result**: Correctly routed to `engagement_agent`. Suggests dinosaur figures and a spinning top leveraging Sam's known likes.

### Test Case 3: Default/Fallback Route
- **Query**: `"Tell me a story."`
- **Result**: Correctly routed to `default_agent`. Generated a beautiful story customized for Sam incorporating all the details of the profile.

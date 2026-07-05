# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import json
from typing import Any, Literal
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent, Context
from google.adk.apps import App
from google.adk.events.event import Event
from google.adk.models import Gemini
from google.adk.workflow import Workflow
from google.genai import types
import google.auth

# Setup environment dynamically
if not os.environ.get("GEMINI_API_KEY"):
    try:
        _, project_id = google.auth.default()
        os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
        os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
        os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"
    except Exception:
        # Fallback if no GCP authentication is available
        pass

# Define model instance
model_instance = Gemini(
    model="gemini-2.5-flash",
    retry_options=types.HttpRetryOptions(attempts=3),
)

# Output Schema for LLM agents
class AdviceOutput(BaseModel):
    response: str = Field(description="The tailored strategy, response, or guidance for the user.")

# Output Schema for behavior classifier
class BehaviorAnalysis(BaseModel):
    severity: Literal["mild", "moderate", "safety_risk"] = Field(
        description="The severity level of the behavior: mild, moderate, or safety_risk."
    )
    likely_trigger: str = Field(
        description="A short guess at what is causing the behavior."
    )

# Define LLM Agents
behavior_classifier = LlmAgent(
    name="behavior_classifier",
    model=model_instance,
    instruction=(
        "You are a behavior classifier. Analyze the user's description of what the child is doing "
        "and classify the severity (mild, moderate, or safety_risk) and identify the likely trigger. "
        "Child Profile: {child_profile}"
    ),
    output_schema=BehaviorAnalysis,
)

recommendation_agent = LlmAgent(
    name="recommendation_agent",
    model=model_instance,
    instruction=(
        "You are a child support assistant. Provide ONE specific, personalized suggestion "
        "to help with the situation. Use the child's profile (known likes, past calming strategies) "
        "from the state to customize this suggestion. You must never diagnose any condition. "
        "Child Profile: {child_profile}"
    ),
    output_schema=AdviceOutput,
)

safety_response_agent = LlmAgent(
    name="safety_response_agent",
    model=model_instance,
    instruction=(
        "You are a safety child support assistant. Provide ONE short, cautious tip only "
        "to address this safety risk. Do not write an elaborate plan and do not diagnose "
        "any condition. You must always end by telling the mother to also talk to the child's "
        "pediatrician or therapist about this. "
        "Child Profile: {child_profile}"
    ),
    output_schema=AdviceOutput,
)

# Function nodes
def load_profile(node_input: Any) -> Event:
    """Reads the child profile from disk and stores it in the workflow's state."""
    app_dir = os.path.dirname(os.path.abspath(__file__))
    possible_paths = [
        os.path.join(app_dir, "..", "..", "child_profile.json"),  # workspace root
        os.path.join(app_dir, "..", "child_profile.json"),        # project root
        os.path.join(app_dir, "child_profile.json"),               # app folder
        "child_profile.json",
        "../child_profile.json",
        r"c:\kaggle-capstone\child_profile.json",
    ]
    
    profile_path = None
    for p in possible_paths:
        if os.path.exists(p):
            profile_path = p
            break
            
    if not profile_path:
        raise FileNotFoundError(f"Could not locate child_profile.json in any of the search paths: {possible_paths}")
        
    with open(profile_path, "r", encoding="utf-8") as f:
        profile_data = json.load(f)
        
    # Store in state and propagate user input (the query) downstream as node output
    return Event(
        output=node_input,
        state={
            "child_profile": profile_data,
            "user_query": str(node_input)
        }
    )

def severity_router(ctx: Context, node_input: BehaviorAnalysis) -> Event:
    """Reads the severity field from behavior_classifier and routes accordingly."""
    if isinstance(node_input, dict):
        severity = node_input.get("severity", "mild")
        likely_trigger = node_input.get("likely_trigger", "")
    else:
        severity = getattr(node_input, "severity", "mild")
        likely_trigger = getattr(node_input, "likely_trigger", "")
        
    route = "safety_risk" if severity == "safety_risk" else "mild_moderate"
    
    # Retrieve original user query from state to pass to downstream nodes
    user_query = ctx.state.get("user_query", "")
    
    return Event(
        output=user_query,
        route=route,
        state={
            "severity": severity,
            "likely_trigger": likely_trigger
        }
    )

# Define the Workflow using Graph Workflow API
root_agent = Workflow(
    name="child_support_agent",
    edges=[
        ('START', load_profile),
        (load_profile, behavior_classifier),
        (behavior_classifier, severity_router),
        (severity_router, {
            "mild_moderate": recommendation_agent,
            "safety_risk": safety_response_agent,
        })
    ]
)

app = App(
    root_agent=root_agent,
    name="app",
)

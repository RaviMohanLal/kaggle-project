import sys
from google.adk.runners import Runner
try:
    from google.adk.events.request_input import RequestInput
    print("Imported RequestInput successfully")
    print(dir(RequestInput))
except ImportError as e:
    print("Could not import RequestInput:", e)

from google.adk.events.event import Event
print("Event attributes:", dir(Event))

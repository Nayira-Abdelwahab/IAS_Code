from agent.agent import run_agent


print("TEST: Asking a question not covered by the lectures...")

response = run_agent(
    "According to my uploaded lectures, "
    "what is the history of the Roman Empire?"
)

print("\nAGENT RESPONSE:")
print(response)
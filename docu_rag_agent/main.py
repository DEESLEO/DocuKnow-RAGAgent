#This is for the CLI interface to interact with the DocuRagAgent. It creates an agent instance and allows the user to input queries in a loop until they choose to exit.
# It uses the create_agent function from agent_factory.py to set up the agent and processes user input to get responses from the agent.


from agent_factory import create_agent

def main():
    session_id = "cli-session"
    agent = create_agent(session_id)

    print("CLI DocuRagAgent. Type 'exit' to quit.")
    while True:
        q = input("\nYou: ")
        if q.lower().strip() in ("exit", "quit"):
            break
        result = agent.invoke({"input": q})
        print("\nAgent:", result["output"])

if __name__ == "__main__":
    main()

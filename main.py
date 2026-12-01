from agent import create_plan

print("AI Research Assistant Agent")
print("--------------------------")

goal = input("\nEnter your goal: ")

print("\nAgent is preparing a plan...\n")

plan = create_plan(goal)

print("Agent's Plan:")
print(plan)
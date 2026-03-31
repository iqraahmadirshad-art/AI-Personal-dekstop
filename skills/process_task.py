# Skill: Process Task
# Description: Process a task file from the Needs_Action folder

# This skill demonstrates how AI functionality can be implemented as Agent Skills
# It processes a task file and moves it through the workflow

def process_task(task_file_path):
    """
    Process a task file and update the system accordingly
    """
    import os
    from pathlib import Path

    # Read the task file
    with open(task_file_path, 'r') as f:
        content = f.read()

    print(f"Processing task: {task_file_path}")
    print("Content preview:", content[:200])

    # Move to Done folder after processing
    task_path = Path(task_file_path)
    done_folder = task_path.parent.parent / "Done"
    done_folder.mkdir(exist_ok=True)

    done_path = done_folder / f"DONE_{task_path.name}"

    # For demonstration, we'll just copy the file
    import shutil
    shutil.copy2(task_file_path, done_path)

    print(f"Task processed and moved to: {done_path}")

    # Update Dashboard
    dashboard_path = task_path.parent.parent / "Dashboard.md"
    if dashboard_path.exists():
        with open(dashboard_path, 'r') as f:
            dashboard_content = f.read()

        # Update stats in dashboard
        if "Tasks Processed Today: 0" in dashboard_content:
            dashboard_content = dashboard_content.replace(
                "Tasks Processed Today: 0",
                "Tasks Processed Today: 1"
            )
        elif "Tasks Processed Today:" in dashboard_content:
            # Find the line and increment the counter
            import re
            pattern = r'(Tasks Processed Today: )(\d+)'
            dashboard_content = re.sub(pattern,
                                     lambda m: m.group(1) + str(int(m.group(2)) + 1),
                                     dashboard_content)

        with open(dashboard_path, 'w') as f:
            f.write(dashboard_content)

        print("Dashboard updated with processed task count")

# Example usage
# process_task("./Needs_Action/example_task.md")
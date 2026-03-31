# Skill: Monitor Files
# Description: Monitor the Drop_Folder for new files and create action items

def monitor_files():
    """
    Monitor the drop folder for new files and create corresponding action items
    """
    import os
    from pathlib import Path
    import time
    import shutil
    from datetime import datetime

    vault_path = Path(".")
    drop_folder = vault_path / "Drop_Folder"
    needs_action = vault_path / "Needs_Action"

    # Create folders if they don't exist
    drop_folder.mkdir(exist_ok=True)
    needs_action.mkdir(exist_ok=True)

    print(f"Monitoring {drop_folder} for new files...")

    # Check for new files in the drop folder
    new_files = list(drop_folder.glob("*"))

    if new_files:
        print(f"Found {len(new_files)} new files to process:")
        for file_path in new_files:
            if file_path.is_file():
                print(f"  - {file_path.name}")

                # Create an action item for each new file
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                action_filename = f"PROCESS_FILE_{timestamp}_{file_path.name}.md"
                action_path = needs_action / action_filename

                with open(action_path, 'w') as f:
                    f.write(f"""---
type: file_processing
filename: {file_path.name}
size: {file_path.stat().st_size}
timestamp: {datetime.now().isoformat()}
status: pending
priority: medium
---

# File Processing Task

## File Information
- **Name**: {file_path.name}
- **Size**: {file_path.stat().st_size} bytes
- **Path**: {file_path}
- **Received**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Processing Steps
1. [ ] Review file content
2. [ ] Determine appropriate action based on Company Handbook
3. [ ] Execute required action
4. [ ] Update Dashboard
5. [ ] Move to Done folder

## Notes
Process this file according to the guidelines in Company_Handbook.md
""")

                print(f"  Created action item: {action_path.name}")
    else:
        print("No new files found in drop folder.")

# Example usage
# monitor_files()
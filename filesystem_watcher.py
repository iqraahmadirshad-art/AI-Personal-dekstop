"""
File System Watcher for AI Employee

Monitors a designated drop folder for new files and creates action items
in the Needs_Action folder when new files are detected.
"""

import time
import logging
from pathlib import Path
import shutil
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from datetime import datetime
import json

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DropFolderHandler(FileSystemEventHandler):
    """Handles file system events in the monitored folder."""

    def __init__(self, vault_path: str):
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        self.inbox = self.vault_path / 'Inbox'
        self.logs = self.vault_path / 'Logs'

        # Ensure directories exist
        self.needs_action.mkdir(exist_ok=True)
        self.inbox.mkdir(exist_ok=True)
        self.logs.mkdir(exist_ok=True)

    def on_created(self, event):
        """Handle file creation events."""
        if event.is_directory:
            return

        source = Path(event.src_path)
        logger.info(f"New file detected: {source.name}")

        # Copy file to Inbox for initial processing
        inbox_dest = self.inbox / f'NEW_{source.name}'
        if not inbox_dest.exists():
            shutil.copy2(source, inbox_dest)

        # Create metadata file in Needs_Action
        self.create_metadata_file(source, inbox_dest)

    def on_modified(self, event):
        """Handle file modification events."""
        if event.is_directory:
            return

        source = Path(event.src_path)
        logger.info(f"File modified: {source.name}")

        # Create metadata file in Needs_Action to trigger processing
        self.create_metadata_file(source, source, event_type="modified")

    def create_metadata_file(self, source: Path, dest: Path, event_type: str = "created"):
        """Create a metadata file in Needs_Action to trigger processing."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        meta_filename = f"{event_type.upper()}_FILE_{timestamp}_{dest.name}.md"
        meta_path = self.needs_action / meta_filename

        # Determine file type based on extension
        file_extension = source.suffix.lower()
        if file_extension in ['.pdf', '.doc', '.docx']:
            file_type = "document"
        elif file_extension in ['.jpg', '.jpeg', '.png', '.gif']:
            file_type = "image"
        elif file_extension in ['.csv', '.xlsx']:
            file_type = "spreadsheet"
        else:
            file_type = "general"

        metadata_content = f"""---
type: file_drop
event_type: {event_type}
original_name: {source.name}
destination_path: {str(dest)}
size_bytes: {source.stat().st_size}
timestamp: {datetime.now().isoformat()}
priority: medium
status: pending
file_type: {file_type}
---

# New File Notification

## File Details
- **Name**: {source.name}
- **Size**: {source.stat().st_size} bytes
- **Type**: {file_type}
- **Detected**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Processing Instructions
1. Review the file content
2. Determine appropriate action based on Company Handbook
3. Move to appropriate processing queue
4. Update Dashboard with status

## Suggested Actions
- [ ] Review content
- [ ] Classify importance
- [ ] Take appropriate action per Company Handbook
- [ ] Update Dashboard
- [ ] Archive when complete

## Source Information
- **Event**: {event_type.title()} file
- **Original Path**: {source}
- **Destination**: {dest}
"""

        with open(meta_path, 'w', encoding='utf-8') as f:
            f.write(metadata_content)

        logger.info(f"Created action file: {meta_path}")

def start_watcher(vault_path: str, watch_folder: str = None):
    """
    Start the file system watcher.

    Args:
        vault_path: Path to the Obsidian vault
        watch_folder: Optional specific folder to watch (defaults to vault root)
    """
    vault_path = Path(vault_path)
    watch_path = Path(watch_folder) if watch_folder else vault_path

    # Create a dedicated drop folder if one doesn't exist
    drop_folder = vault_path / "Drop_Folder"
    drop_folder.mkdir(exist_ok=True)

    event_handler = DropFolderHandler(vault_path)
    observer = Observer()
    observer.schedule(event_handler, str(drop_folder), recursive=False)

    logger.info(f"Starting file watcher for: {drop_folder}")
    logger.info(f"Monitoring for new files in: {drop_folder}")
    logger.info(f"Action files will be created in: {vault_path}/Needs_Action")

    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping file watcher...")
        observer.stop()
    observer.join()

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        vault_path = sys.argv[1]
    else:
        # Default to current directory
        vault_path = "."

    start_watcher(vault_path)
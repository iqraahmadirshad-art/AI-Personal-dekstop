# Test Scenario for AI Employee

## Objective
Test the Bronze Tier implementation by simulating a file drop scenario.

## Steps to Test

1. Place a test file in the Drop_Folder:
   ```bash
   echo "Test document content" > ./Drop_Folder/test_document.txt
   ```

2. The filesystem_watcher.py should detect this file and create an action item in Needs_Action.

3. The orchestrator.py should process the action item and move it to the Done folder.

4. The Dashboard.md should be updated with the processing statistics.

## Expected Behavior
- A new file appears in the Needs_Action folder with processing instructions
- After processing, the file moves to the Done folder
- Dashboard.md shows an incremented "Tasks Processed Today" count
- Log entries appear in the Logs folder

## Verification
Check the following after running the test:
- [ ] New action file created in Needs_Action
- [ ] Action file moved to Done folder
- [ ] Dashboard.md task count incremented
- [ ] No errors in console output

## Files Created During Test
- Input: `./Drop_Folder/test_document.txt`
- Action Item: `./Needs_Action/PROCESS_FILE_[timestamp]_test_document.txt.md`
- Completed: `./Done/DONE_PROCESS_FILE_[timestamp]_test_document.txt.md`
- Updated: `./Dashboard.md`

This test verifies that all Bronze Tier requirements are functioning correctly.
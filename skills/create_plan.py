"""
Planning Agent Skill for AI Employee - Silver Tier

Creates detailed Plan.md files with task breakdowns, checklists,
and progress tracking for complex multi-step tasks.

This implements the "Reasoning Layer" from the hackathon architecture.
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import re
import json

logger = logging.getLogger(__name__)

class PlanningAgent:
    """
    Planning Agent that creates and manages Plan.md files.
    
    Analyzes tasks from Needs_Action folder and creates structured
    plans with checkboxes, dependencies, and progress tracking.
    """
    
    def __init__(self, vault_path: str):
        """
        Initialize Planning Agent.
        
        Args:
            vault_path: Path to the Obsidian vault
        """
        self.vault_path = Path(vault_path)
        self.plans_folder = self.vault_path / 'Plans'
        self.needs_action = self.vault_path / 'Needs_Action'
        self.done = self.vault_path / 'Done'
        self.logs = self.vault_path / 'Logs'
        
        # Ensure directories exist
        for folder in [self.plans_folder, self.needs_action, self.done, self.logs]:
            folder.mkdir(exist_ok=True, parents=True)
        
        # Task type to plan template mapping
        self.plan_templates = {
            'email': self._email_response_plan,
            'whatsapp': self._message_response_plan,
            'file_drop': self._file_processing_plan,
            'linkedin_post': self._linkedin_post_plan,
            'payment': self._payment_plan,
            'meeting': self._meeting_plan,
            'general': self._general_plan
        }
    
    def analyze_task(self, task_file: Path) -> Dict:
        """
        Analyze a task file to determine plan type and requirements.
        
        Args:
            task_file: Path to task file in Needs_Action
            
        Returns:
            Dictionary with task analysis
        """
        try:
            with open(task_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract metadata from frontmatter
            metadata = self._extract_frontmatter(content)
            
            # Determine task type
            task_type = metadata.get('type', 'general')
            
            # Determine priority
            priority = metadata.get('priority', 'medium')
            
            # Check if requires approval
            requires_approval = self._check_requires_approval(content, metadata)
            
            # Estimate complexity (number of steps)
            complexity = self._estimate_complexity(content, metadata)
            
            return {
                'task_file': task_file,
                'task_type': task_type,
                'priority': priority,
                'requires_approval': requires_approval,
                'complexity': complexity,
                'metadata': metadata,
                'content': content
            }
            
        except Exception as e:
            logger.error(f"Error analyzing task: {e}")
            return None
    
    def _extract_frontmatter(self, content: str) -> Dict:
        """Extract YAML frontmatter from content."""
        metadata = {}
        
        # Simple frontmatter extraction
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if frontmatter_match:
            frontmatter = frontmatter_match.group(1)
            for line in frontmatter.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    metadata[key.strip()] = value.strip()
        
        return metadata
    
    def _check_requires_approval(self, content: str, metadata: Dict) -> bool:
        """Check if task requires human approval."""
        # Check for approval-related keywords
        approval_keywords = ['approval', 'approve', 'payment', 'invoice', 'contract', 'legal']
        
        # Check metadata
        if metadata.get('priority') == 'high':
            return True
        
        # Check content
        content_lower = content.lower()
        for keyword in approval_keywords:
            if keyword in content_lower:
                return True
        
        # Check for payment amounts
        if 'amount' in metadata:
            try:
                amount = float(metadata['amount'].replace('$', ''))
                if amount > 100:  # Threshold from Company Handbook
                    return True
            except:
                pass
        
        return False
    
    def _estimate_complexity(self, content: str, metadata: Dict) -> int:
        """Estimate task complexity (1-5 scale)."""
        complexity = 1
        
        # Check content length
        if len(content) > 1000:
            complexity += 1
        
        # Check for multiple action items
        action_items = content.count('- [ ]')
        if action_items > 3:
            complexity += 1
        
        # Check for attachments
        if 'attachment' in metadata or 'file' in metadata.get('type', ''):
            complexity += 1
        
        # Check priority
        if metadata.get('priority') == 'high':
            complexity += 1
        
        # Check for external dependencies
        if any(word in content.lower() for word in ['api', 'external', 'third-party', 'integration']):
            complexity += 1
        
        return min(complexity, 5)
    
    def create_plan(self, task_analysis: Dict) -> Optional[Path]:
        """
        Create a Plan.md file based on task analysis.
        
        Args:
            task_analysis: Dictionary from analyze_task
            
        Returns:
            Path to created plan file
        """
        try:
            task_type = task_analysis['task_type']
            
            # Get appropriate template
            template_func = self.plan_templates.get(task_type, self._general_plan)
            plan_content = template_func(task_analysis)
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = task_analysis['task_file'].stem[:50]
            filename = f"PLAN_{task_type.upper()}_{timestamp}_{safe_name}.md"
            
            filepath = self.plans_folder / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(plan_content)
            
            logger.info(f"Created plan: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating plan: {e}")
            return None
    
    def _email_response_plan(self, task: Dict) -> str:
        """Generate plan for email response task."""
        metadata = task['metadata']
        
        return f"""---
type: plan
task_type: email_response
created: {datetime.now().isoformat()}
status: pending
priority: {metadata.get('priority', 'medium')}
requires_approval: {str(task['requires_approval']).lower()}
complexity: {task['complexity']}
---

# Email Response Plan

## Objective
Process and respond to email from {metadata.get('from', 'Unknown sender')}

## Task Information
- **From**: {metadata.get('from', 'Unknown')}
- **Subject**: {metadata.get('subject', 'No subject')}
- **Received**: {metadata.get('received', 'Unknown')}
- **Priority**: {metadata.get('priority', 'medium').upper()}

## Steps

### Phase 1: Analysis
- [ ] Read email content thoroughly
- [ ] Identify sender's intent and requirements
- [ ] Check sender history in vault
- [ ] Determine response type needed

### Phase 2: Research (if needed)
- [ ] Gather required information
- [ ] Check Company Handbook for guidelines
- [ ] Verify any facts or figures

### Phase 3: Draft Response
- [ ] Draft professional response
- [ ] Include all requested information
- [ ] Add appropriate signature
- [ ] Review for clarity and tone

### Phase 4: Approval (if required)
{self._approval_section(task)}

### Phase 5: Send & Archive
- [ ] Send email via Email MCP
- [ ] Mark original email as read
- [ ] Archive email thread
- [ ] Update Dashboard
- [ ] Move task to Done folder

## Dependencies
- Email MCP server must be configured
- Approval required: {str(task['requires_approval']).lower()}

## Estimated Time
{self._estimate_time(task['complexity'])}

## Notes
{self._generate_notes(task)}

---
*Created by Planning Agent at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    def _message_response_plan(self, task: Dict) -> str:
        """Generate plan for WhatsApp/message response task."""
        metadata = task['metadata']
        
        return f"""---
type: plan
task_type: message_response
created: {datetime.now().isoformat()}
status: pending
priority: {metadata.get('priority', 'medium')}
requires_approval: {str(task['requires_approval']).lower()}
complexity: {task['complexity']}
---

# Message Response Plan

## Objective
Process and respond to {metadata.get('type', 'message')} from {metadata.get('from', 'Unknown sender')}

## Task Information
- **From**: {metadata.get('from', 'Unknown')}
- **Platform**: {metadata.get('type', 'WhatsApp').replace('_', ' ').title()}
- **Received**: {metadata.get('received', 'Unknown')}
- **Priority**: {metadata.get('priority', 'medium').upper()}
- **Business Lead**: {metadata.get('is_business_lead', 'false')}

## Steps

### Phase 1: Analysis
- [ ] Read message content
- [ ] Identify urgency and intent
- [ ] Check if business lead
- [ ] Determine response priority

### Phase 2: Response Strategy
- [ ] For business leads: Prepare value proposition
- [ ] For support queries: Gather solution information
- [ ] For payment queries: Verify payment status
- [ ] For general: Draft appropriate response

### Phase 3: Draft Response
- [ ] Draft response per Company Handbook
- [ ] Ensure professional tone
- [ ] Include call-to-action if appropriate
- [ ] Review for clarity

### Phase 4: Approval
{self._approval_section(task)}

### Phase 5: Send & Follow-up
- [ ] Send message via appropriate MCP
- [ ] Set follow-up reminder if needed
- [ ] Update Dashboard
- [ ] Move to Done folder

## Dependencies
- WhatsApp/Communication MCP configured
- Approval required: {str(task['requires_approval']).lower()}

## Estimated Time
{self._estimate_time(task['complexity'])}

## Notes
{self._generate_notes(task)}

---
*Created by Planning Agent*
"""
    
    def _file_processing_plan(self, task: Dict) -> str:
        """Generate plan for file processing task."""
        metadata = task['metadata']
        
        return f"""---
type: plan
task_type: file_processing
created: {datetime.now().isoformat()}
status: pending
priority: {metadata.get('priority', 'medium')}
requires_approval: {str(task['requires_approval']).lower()}
complexity: {task['complexity']}
---

# File Processing Plan

## Objective
Process file: {metadata.get('original_name', metadata.get('filename', 'Unknown file'))}

## File Information
- **Name**: {metadata.get('original_name', metadata.get('filename', 'Unknown'))}
- **Type**: {metadata.get('file_type', 'Unknown')}
- **Size**: {metadata.get('size_bytes', 'Unknown')} bytes
- **Received**: {metadata.get('timestamp', 'Unknown')}

## Steps

### Phase 1: File Analysis
- [ ] Identify file type and format
- [ ] Check file size and integrity
- [ ] Scan for security issues (if applicable)
- [ ] Determine processing requirements

### Phase 2: Content Processing
- [ ] Extract/parse file content
- [ ] Categorize information
- [ ] Identify required actions
- [ ] Link to relevant tasks/projects

### Phase 3: Action Execution
- [ ] Execute required actions based on content
- [ ] Update relevant records
- [ ] Create follow-up tasks if needed
- [ ] Generate reports if required

### Phase 4: Documentation
- [ ] Log processing actions
- [ ] Update metadata
- [ ] Archive in appropriate location
- [ ] Update Dashboard

## Dependencies
- File type support available
- Required tools/libraries installed

## Estimated Time
{self._estimate_time(task['complexity'])}

## Notes
{self._generate_notes(task)}

---
*Created by Planning Agent*
"""
    
    def _linkedin_post_plan(self, task: Dict) -> str:
        """Generate plan for LinkedIn post task."""
        return f"""---
type: plan
task_type: linkedin_post
created: {datetime.now().isoformat()}
status: pending
priority: medium
requires_approval: true
complexity: 2
---

# LinkedIn Post Plan

## Objective
Create and publish business post to LinkedIn for lead generation

## Post Details
- **Type**: Business content for sales/leads
- **Platform**: LinkedIn
- **Approval Required**: Yes (always)

## Steps

### Phase 1: Content Generation
- [ ] Select post template (value proposition, educational, case study, etc.)
- [ ] Customize content for current business goals
- [ ] Add relevant hashtags
- [ ] Review content quality

### Phase 2: Review
- [ ] Check content against Company Handbook
- [ ] Verify accuracy of claims/statistics
- [ ] Ensure professional tone
- [ ] Check hashtag relevance

### Phase 3: Approval Request
- [ ] Create approval request file
- [ ] Move to Pending_Approval folder
- [ ] Notify human for review
- [ ] Wait for approval

### Phase 4: Publishing (after approval)
- [ ] Receive approval from /Approved folder
- [ ] Post to LinkedIn via MCP
- [ ] Verify post published successfully
- [ ] Log post details

### Phase 5: Monitoring
- [ ] Monitor engagement (likes, comments, shares)
- [ ] Respond to comments
- [ ] Track lead generation
- [ ] Update Dashboard with results

## Dependencies
- LinkedIn MCP configured
- Human approval required

## Estimated Time
30-60 minutes (including approval wait time)

## Success Metrics
- Post published successfully
- Engagement tracked
- Leads generated (if any)

---
*Created by Planning Agent*
"""
    
    def _payment_plan(self, task: Dict) -> str:
        """Generate plan for payment task."""
        metadata = task['metadata']
        
        return f"""---
type: plan
task_type: payment
created: {datetime.now().isoformat()}
status: pending
priority: {metadata.get('priority', 'high')}
requires_approval: true
complexity: {min(task['complexity'] + 1, 5)}
---

# Payment Processing Plan

## ⚠️ HIGH PRIORITY - REQUIRES HUMAN APPROVAL

## Objective
Process payment request: {metadata.get('subject', metadata.get('recipient', 'Unknown'))}

## Payment Details
- **Amount**: {metadata.get('amount', 'Unknown')}
- **Recipient**: {metadata.get('recipient', metadata.get('from', 'Unknown'))}
- **Reference**: {metadata.get('reference', metadata.get('subject', 'N/A'))}
- **Due Date**: {metadata.get('due_date', 'Not specified')}

## Steps

### Phase 1: Verification
- [ ] Verify invoice/payment request authenticity
- [ ] Check against Company Handbook thresholds
- [ ] Confirm budget availability
- [ ] Validate recipient details

### Phase 2: Documentation
- [ ] Record payment details in accounting
- [ ] Attach supporting documents
- [ ] Create audit trail
- [ ] Log in payment register

### Phase 3: Approval (REQUIRED)
- [ ] Create approval request file
- [ ] Include all payment details
- [ ] Move to Pending_Approval folder
- [ ] ⏳ WAIT for human approval

### Phase 4: Execution (after approval)
- [ ] Receive approval from /Approved folder
- [ ] Process payment via banking MCP
- [ ] Record transaction ID
- [ ] Generate payment confirmation

### Phase 5: Follow-up
- [ ] Send payment confirmation to recipient
- [ ] Update accounting records
- [ ] File payment documentation
- [ ] Update Dashboard

## ⚠️ Security Notes
- NEVER process payments without approval
- ALWAYS verify recipient for new payees
- Double-check amounts before processing
- Maintain complete audit trail

## Dependencies
- Banking/Payment MCP configured
- Human approval REQUIRED
- Accounting system access

## Estimated Time
1-2 hours (including approval process)

---
*Created by Planning Agent*
"""
    
    def _meeting_plan(self, task: Dict) -> str:
        """Generate plan for meeting scheduling task."""
        metadata = task['metadata']
        
        return f"""---
type: plan
task_type: meeting
created: {datetime.now().isoformat()}
status: pending
priority: {metadata.get('priority', 'medium')}
requires_approval: false
complexity: {task['complexity']}
---

# Meeting Scheduling Plan

## Objective
Schedule and coordinate meeting: {metadata.get('subject', 'Business meeting')}

## Meeting Details
- **Requestor**: {metadata.get('from', 'Unknown')}
- **Subject**: {metadata.get('subject', 'Meeting')}
- **Preferred Time**: {metadata.get('preferred_time', 'Not specified')}
- **Priority**: {metadata.get('priority', 'medium')}

## Steps

### Phase 1: Requirements Gathering
- [ ] Identify meeting purpose
- [ ] Determine required attendees
- [ ] Check duration needed
- [ ] Note any special requirements

### Phase 2: Calendar Coordination
- [ ] Check available time slots
- [ ] Avoid conflicts with existing meetings
- [ ] Consider timezone differences
- [ ] Prepare alternative options

### Phase 3: Response
- [ ] Draft response with time options
- [ ] Include meeting details (purpose, duration, attendees)
- [ ] Add calendar invite information
- [ ] Send to all attendees

### Phase 4: Confirmation
- [ ] Receive confirmation from attendees
- [ ] Send calendar invites
- [ ] Set reminder notifications
- [ ] Prepare meeting agenda if needed

### Phase 5: Follow-up
- [ ] Send reminder 24 hours before
- [ ] Prepare meeting notes template
- [ ] Update Dashboard
- [ ] Move to Done folder

## Dependencies
- Calendar MCP configured (optional)
- Email MCP for communication

## Estimated Time
30-45 minutes

---
*Created by Planning Agent*
"""
    
    def _general_plan(self, task: Dict) -> str:
        """Generate generic plan for unclassified tasks."""
        metadata = task['metadata']
        
        return f"""---
type: plan
task_type: general
created: {datetime.now().isoformat()}
status: pending
priority: {metadata.get('priority', 'medium')}
requires_approval: {str(task['requires_approval']).lower()}
complexity: {task['complexity']}
---

# Task Processing Plan

## Objective
Process task from: {task['task_file'].name}

## Task Information
- **Type**: {metadata.get('type', 'General task')}
- **Priority**: {metadata.get('priority', 'medium')}
- **Created**: {metadata.get('timestamp', metadata.get('received', 'Unknown'))}

## Steps

### Phase 1: Analysis
- [ ] Read task details thoroughly
- [ ] Identify required actions
- [ ] Check Company Handbook for guidelines
- [ ] Determine if approval needed

### Phase 2: Execution
- [ ] Execute primary action
- [ ] Handle any dependencies
- [ ] Document actions taken
- [ ] Verify completion

### Phase 3: Approval (if required)
{self._approval_section(task)}

### Phase 4: Completion
- [ ] Update Dashboard
- [ ] Archive task files
- [ ] Log completion
- [ ] Move to Done folder

## Dependencies
- As determined during analysis

## Estimated Time
{self._estimate_time(task['complexity'])}

## Notes
{self._generate_notes(task)}

---
*Created by Planning Agent*
"""
    
    def _approval_section(self, task: Dict) -> str:
        """Generate approval section content."""
        if not task['requires_approval']:
            return "- [ ] No approval required for this task\n"
        
        return f"""- [ ] Create approval request file in Pending_Approval folder
- [ ] Include all relevant details
- [ ] ⏳ WAIT for human review
- [ ] Check /Approved folder for approval
- [ ] Proceed only after approval received
"""
    
    def _estimate_time(self, complexity: int) -> str:
        """Estimate task completion time based on complexity."""
        time_estimates = {
            1: "5-10 minutes",
            2: "10-20 minutes",
            3: "20-40 minutes",
            4: "40-60 minutes",
            5: "1-2 hours"
        }
        return time_estimates.get(complexity, "Unknown")
    
    def _generate_notes(self, task: Dict) -> str:
        """Generate contextual notes for the plan."""
        notes = []
        
        if task['requires_approval']:
            notes.append("- ⚠️ This task requires human approval before proceeding")
        
        if task['priority'] == 'high':
            notes.append("- ⚡ High priority - handle with urgency")
        
        if task['complexity'] >= 4:
            notes.append("- 🧩 Complex task - may require multiple steps")
        
        if not notes:
            notes.append("- Standard processing applies")
        
        return "\n".join(notes)
    
    def process_all_tasks(self) -> List[Path]:
        """
        Process all tasks in Needs_Action folder and create plans.
        
        Returns:
            List of created plan file paths
        """
        created_plans = []
        
        # Get all task files
        task_files = list(self.needs_action.glob("*.md"))
        
        for task_file in task_files:
            try:
                # Analyze task
                analysis = self.analyze_task(task_file)
                if analysis:
                    # Create plan
                    plan_path = self.create_plan(analysis)
                    if plan_path:
                        created_plans.append(plan_path)
                        
            except Exception as e:
                logger.error(f"Error processing task {task_file}: {e}")
        
        return created_plans


# Main entry point
if __name__ == "__main__":
    import sys
    
    vault_path = sys.argv[1] if len(sys.argv) > 1 else "."
    
    agent = PlanningAgent(vault_path)
    
    print("\n=== Planning Agent ===")
    print(f"Vault: {vault_path}")
    print("Processing tasks in Needs_Action folder...\n")
    
    plans = agent.process_all_tasks()
    
    if plans:
        print(f"✓ Created {len(plans)} plan(s):")
        for plan in plans:
            print(f"  - {plan.name}")
    else:
        print("No tasks found to plan.")
    
    print("\nPlanning complete!")

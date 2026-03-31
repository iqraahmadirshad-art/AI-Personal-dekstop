"""
Human-in-the-Loop Approval Workflow Skill for AI Employee - Silver Tier

Manages the approval workflow system where sensitive actions require
human review before execution.

This implements the "Human-in-the-Loop Pattern" from the hackathon document.
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import json
import shutil
import re

logger = logging.getLogger(__name__)

class ApprovalWorkflow:
    """
    Human-in-the-Loop Approval Workflow Manager.
    
    Manages approval requests through the file-based system:
    /Pending_Approval -> Human Review -> /Approved -> Execute -> /Done
                                      -> /Rejected -> Archive
    """
    
    # Approval categories with different thresholds
    APPROVAL_CATEGORIES = {
        'payment': {
            'auto_approve_threshold': 50.0,  # Auto-approve under $50
            'require_approval_threshold': 100.0,  # Always require approval over $100
            'expiry_hours': 24
        },
        'email': {
            'auto_approve_threshold': None,  # Always require approval for new contacts
            'require_approval_threshold': 0,
            'expiry_hours': 48
        },
        'linkedin_post': {
            'auto_approve_threshold': None,
            'require_approval_threshold': 0,
            'expiry_hours': 72
        },
        'general': {
            'auto_approve_threshold': None,
            'require_approval_threshold': 0,
            'expiry_hours': 48
        }
    }
    
    def __init__(self, vault_path: str):
        """
        Initialize Approval Workflow.
        
        Args:
            vault_path: Path to the Obsidian vault
        """
        self.vault_path = Path(vault_path)
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.approved = self.vault_path / 'Approved'
        self.rejected = self.vault_path / 'Rejected'
        self.done = self.vault_path / 'Done'
        self.logs = self.vault_path / 'Logs'
        self.in_progress = self.vault_path / 'In_Progress'
        
        # Ensure directories exist
        for folder in [self.pending_approval, self.approved, self.rejected, 
                       self.done, self.logs, self.in_progress]:
            folder.mkdir(exist_ok=True, parents=True)
        
        # Load company handbook rules
        self.approval_rules = self._load_approval_rules()
    
    def _load_approval_rules(self) -> Dict:
        """Load approval rules from Company Handbook."""
        handbook_path = self.vault_path / 'Company_Handbook.md'
        
        rules = {
            'payment_threshold': 100.0,
            'new_vendor_always_approve': True,
            'contract_always_approve': True,
            'email_new_contact_approve': True
        }
        
        if handbook_path.exists():
            try:
                with open(handbook_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Try to extract threshold from handbook
                threshold_match = re.search(r'payments? (?:over|>)\s*\$?(\d+)', content, re.IGNORECASE)
                if threshold_match:
                    rules['payment_threshold'] = float(threshold_match.group(1))
                
            except Exception as e:
                logger.error(f"Error loading handbook: {e}")
        
        return rules
    
    def create_approval_request(self, action_type: str, details: Dict,
                                content: str) -> Optional[Path]:
        """
        Create an approval request file.
        
        Args:
            action_type: Type of action (payment, email, linkedin_post, etc.)
            details: Dictionary of action details
            content: Full content/description of the action
            
        Returns:
            Path to created approval request file
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_subject = details.get('subject', details.get('recipient', action_type))[:30]
            safe_subject = "".join(c for c in safe_subject if c.isalnum() or c in ' -_').strip()
            
            filename = f"APPROVAL_{action_type.upper()}_{timestamp}_{safe_subject}.md"
            filepath = self.pending_approval / filename
            
            # Calculate expiry
            category = self.APPROVAL_CATEGORIES.get(action_type, self.APPROVAL_CATEGORIES['general'])
            expiry_hours = category.get('expiry_hours', 48)
            expiry_time = datetime.now().replace(
                hour=datetime.now().hour + expiry_hours
            ).isoformat()
            
            approval_content = self._format_approval_content(
                action_type, details, content, expiry_time
            )
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(approval_content)
            
            # Log the request
            self._log_action('approval_request_created', {
                'type': action_type,
                'file': str(filepath),
                'details': details
            })
            
            logger.info(f"Created approval request: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating approval request: {e}")
            return None
    
    def _format_approval_content(self, action_type: str, details: Dict,
                                  content: str, expiry_time: str) -> str:
        """Format approval request content."""
        metadata_fields = [
            f"type: approval_request",
            f"action_type: {action_type}",
            f"created: {datetime.now().isoformat()}",
            f"status: pending",
            f"expires: {expiry_time}"
        ]
        
        # Add action-specific metadata
        for key, value in details.items():
            if isinstance(value, (str, int, float, bool)):
                metadata_fields.append(f"{key}: {value}")
        
        metadata = "\n".join(metadata_fields)
        
        # Create instruction section based on action type
        instructions = self._get_approval_instructions(action_type)
        
        return f"""---
{metadata}
---

# Approval Request: {action_type.replace('_', ' ').title()}

## Details
{self._format_details_section(details)}

## Description
{content}

## Approval Instructions
{instructions}

## To Approve
Move this file to `/Approved` folder.

## To Reject
Move this file to `/Rejected` folder with reason.

## To Request Changes
Edit this file with comments, then move back to `/Pending_Approval`.

---
*Created by Approval Workflow at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*Expires: {expiry_time}*
"""
    
    def _format_details_section(self, details: Dict) -> str:
        """Format details section for approval request."""
        lines = []
        for key, value in details.items():
            formatted_key = key.replace('_', ' ').title()
            if isinstance(value, float) and key in ['amount', 'total', 'price']:
                lines.append(f"- **{formatted_key}**: ${value:.2f}")
            else:
                lines.append(f"- **{formatted_key}**: {value}")
        return "\n".join(lines)
    
    def _get_approval_instructions(self, action_type: str) -> str:
        """Get approval instructions based on action type."""
        instructions = {
            'payment': """
⚠️ **PAYMENT APPROVAL**

Before approving:
1. Verify the recipient is legitimate
2. Confirm the amount matches invoice/agreement
3. Check budget availability
4. Ensure proper documentation attached

This payment will be processed immediately upon approval.""",
            
            'email': """
📧 **EMAIL APPROVAL**

Before approving:
1. Review email content for accuracy
2. Verify tone is professional
3. Check recipient email address
4. Ensure attachments are correct

This email will be sent immediately upon approval.""",
            
            'linkedin_post': """
📱 **LINKEDIN POST APPROVAL**

Before approving:
1. Review content for brand alignment
2. Check for typos and errors
3. Verify hashtags are relevant
4. Ensure compliance with company guidelines

This post will be published to LinkedIn immediately upon approval.""",
            
            'general': """
✅ **GENERAL APPROVAL**

Before approving:
1. Review the requested action
2. Verify all details are correct
3. Check for any concerns
4. Ensure proper documentation

This action will be executed immediately upon approval."""
        }
        
        return instructions.get(action_type, instructions['general'])
    
    def check_pending_approvals(self) -> List[Dict]:
        """
        Check all pending approvals and return status.
        
        Returns:
            List of pending approval dictionaries
        """
        pending_files = list(self.pending_approval.glob("APPROVAL_*.md"))
        approvals = []
        
        for filepath in pending_files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Extract metadata
                metadata = self._extract_frontmatter(content)
                
                # Check if expired
                is_expired = self._check_expiry(metadata.get('expires', ''))
                
                approvals.append({
                    'file': filepath,
                    'action_type': metadata.get('action_type', 'unknown'),
                    'created': metadata.get('created', ''),
                    'expires': metadata.get('expires', ''),
                    'is_expired': is_expired,
                    'status': 'pending'
                })
                
            except Exception as e:
                logger.error(f"Error reading approval file {filepath}: {e}")
        
        return approvals
    
    def _extract_frontmatter(self, content: str) -> Dict:
        """Extract YAML frontmatter from content."""
        metadata = {}
        
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if frontmatter_match:
            frontmatter = frontmatter_match.group(1)
            for line in frontmatter.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    metadata[key.strip()] = value.strip()
        
        return metadata
    
    def _check_expiry(self, expiry_str: str) -> bool:
        """Check if approval has expired."""
        if not expiry_str:
            return False
        
        try:
            expiry = datetime.fromisoformat(expiry_str)
            return datetime.now() > expiry
        except:
            return False
    
    def process_approved_files(self) -> Tuple[int, List[Dict]]:
        """
        Process files in /Approved folder.
        
        Returns:
            Tuple of (number processed, list of results)
        """
        approved_files = list(self.approved.glob("APPROVAL_*.md"))
        results = []
        processed = 0
        
        for filepath in approved_files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Extract metadata
                metadata = self._extract_frontmatter(content)
                action_type = metadata.get('action_type', 'general')
                
                # Execute the approved action
                result = self._execute_approved_action(action_type, filepath, content)
                
                if result['success']:
                    # Move to Done
                    done_path = self.done / f"COMPLETED_{filepath.name}"
                    filepath.rename(done_path)
                    processed += 1
                    results.append({
                        'file': str(filepath),
                        'action': action_type,
                        'success': True,
                        'message': 'Action executed successfully'
                    })
                else:
                    results.append({
                        'file': str(filepath),
                        'action': action_type,
                        'success': False,
                        'message': result.get('error', 'Unknown error')
                    })
                
            except Exception as e:
                logger.error(f"Error processing approved file {filepath}: {e}")
                results.append({
                    'file': str(filepath),
                    'action': 'unknown',
                    'success': False,
                    'message': str(e)
                })
        
        return processed, results
    
    def _execute_approved_action(self, action_type: str, filepath: Path,
                                  content: str) -> Dict:
        """
        Execute an approved action.
        
        Args:
            action_type: Type of action to execute
            filepath: Path to approval file
            content: File content
            
        Returns:
            Dictionary with execution status
        """
        try:
            # Extract action details from content
            metadata = self._extract_frontmatter(content)
            
            if action_type == 'payment':
                return self._execute_payment(metadata, content)
            elif action_type == 'email':
                return self._execute_email(metadata, content)
            elif action_type == 'linkedin_post':
                return self._execute_linkedin_post(metadata, content)
            else:
                return self._execute_general(metadata, content)
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _execute_payment(self, metadata: Dict, content: str) -> Dict:
        """Execute approved payment."""
        # This would integrate with banking MCP
        # For now, log the payment
        amount = metadata.get('amount', '0')
        recipient = metadata.get('recipient', 'Unknown')
        
        logger.info(f"PAYMENT APPROVED: ${amount} to {recipient}")
        
        # Log to payment register
        self._log_payment(metadata)
        
        return {
            'success': True,
            'message': f'Payment of ${amount} to {recipient} logged'
        }
    
    def _execute_email(self, metadata: Dict, content: str) -> Dict:
        """Execute approved email send."""
        # This would integrate with Email MCP
        recipient = metadata.get('recipient', metadata.get('to', ''))
        subject = metadata.get('subject', '')
        
        logger.info(f"EMAIL APPROVED: To {recipient}, Subject: {subject}")
        
        return {
            'success': True,
            'message': f'Email to {recipient} ready to send'
        }
    
    def _execute_linkedin_post(self, metadata: Dict, content: str) -> Dict:
        """Execute approved LinkedIn post."""
        # This would integrate with LinkedIn MCP
        logger.info("LINKEDIN POST APPROVED: Ready to publish")
        
        return {
            'success': True,
            'message': 'LinkedIn post ready to publish'
        }
    
    def _execute_general(self, metadata: Dict, content: str) -> Dict:
        """Execute general approved action."""
        action_type = metadata.get('action_type', 'general')
        logger.info(f"ACTION APPROVED: {action_type}")
        
        return {
            'success': True,
            'message': f'Action {action_type} approved'
        }
    
    def _log_payment(self, metadata: Dict):
        """Log payment to register."""
        try:
            log_date = datetime.now().strftime('%Y-%m-%d')
            log_file = self.logs / f'payments_{log_date}.json'
            
            # Load existing logs
            if log_file.exists():
                with open(log_file, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
            else:
                logs = []
            
            # Add new entry
            logs.append({
                'timestamp': datetime.now().isoformat(),
                'amount': metadata.get('amount', 0),
                'recipient': metadata.get('recipient', 'Unknown'),
                'reference': metadata.get('reference', ''),
                'status': 'approved'
            })
            
            # Save logs
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error logging payment: {e}")
    
    def _log_action(self, action_type: str, details: Dict):
        """Log an action to the logs folder."""
        try:
            log_date = datetime.now().strftime('%Y-%m-%d')
            log_file = self.logs / f'approval_workflow_{log_date}.json'
            
            if log_file.exists():
                with open(log_file, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
            else:
                logs = []
            
            logs.append({
                'timestamp': datetime.now().isoformat(),
                'action_type': action_type,
                'details': details
            })
            
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error logging action: {e}")
    
    def reject_approval(self, filepath: Path, reason: str) -> bool:
        """
        Reject an approval request.
        
        Args:
            filepath: Path to approval file
            reason: Reason for rejection
            
        Returns:
            True if successful
        """
        try:
            # Add rejection reason to file
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Add rejection section
            rejection_section = f"""

## Rejection
- **Rejected At**: {datetime.now().isoformat()}
- **Reason**: {reason}
"""
            content += rejection_section
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Move to Rejected folder
            rejected_path = self.rejected / f"REJECTED_{filepath.name}"
            filepath.rename(rejected_path)
            
            # Log
            self._log_action('approval_rejected', {
                'file': str(filepath),
                'reason': reason
            })
            
            logger.info(f"Rejected approval: {filepath.name}, Reason: {reason}")
            return True
            
        except Exception as e:
            logger.error(f"Error rejecting approval: {e}")
            return False
    
    def get_approval_summary(self) -> Dict:
        """Get summary of all approval statuses."""
        pending = len(list(self.pending_approval.glob("APPROVAL_*.md")))
        approved = len(list(self.approved.glob("APPROVAL_*.md")))
        rejected = len(list(self.rejected.glob("REJECTED_*.md")))
        completed = len(list(self.done.glob("COMPLETED_*.md")))
        
        # Get pending details
        pending_list = self.check_pending_approvals()
        expired_count = sum(1 for p in pending_list if p['is_expired'])
        
        return {
            'pending': pending,
            'approved_waiting': approved,
            'rejected': rejected,
            'completed': completed,
            'expired': expired_count,
            'pending_details': pending_list
        }


# Main entry point
if __name__ == "__main__":
    import sys
    
    vault_path = sys.argv[1] if len(sys.argv) > 1 else "."
    
    workflow = ApprovalWorkflow(vault_path)
    
    print("\n=== Approval Workflow Status ===\n")
    
    summary = workflow.get_approval_summary()
    
    print(f"Pending Approvals: {summary['pending']}")
    print(f"Approved (waiting execution): {summary['approved_waiting']}")
    print(f"Rejected: {summary['rejected']}")
    print(f"Completed: {summary['completed']}")
    print(f"Expired: {summary['expired']}")
    
    if summary['pending_details']:
        print("\nPending Items:")
        for item in summary['pending_details']:
            status = "⚠️ EXPIRED" if item['is_expired'] else "⏳ Pending"
            print(f"  - {item['file'].name}: {item['action_type']} {status}")
    
    # Process approved files
    if summary['approved_waiting'] > 0:
        print(f"\nProcessing {summary['approved_waiting']} approved files...")
        processed, results = workflow.process_approved_files()
        print(f"Processed: {processed}")
        for result in results:
            status = "✓" if result['success'] else "✗"
            print(f"  {status} {result['file'].name}: {result['message']}")
    
    print("\nApproval Workflow check complete!")

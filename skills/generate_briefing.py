"""
CEO Briefing Generator Skill for AI Employee - Silver Tier

Generates daily and weekly CEO briefings with business metrics,
completed tasks, bottlenecks, and proactive suggestions.

This implements the "Business Handover" feature from the hackathon document.
"""

import os
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json
import re

logger = logging.getLogger(__name__)

class CEOBriefingGenerator:
    """
    CEO Briefing Generator.
    
    Creates comprehensive business briefings including:
    - Revenue tracking
    - Completed tasks
    - Bottlenecks identification
    - Proactive suggestions
    - Upcoming deadlines
    """
    
    def __init__(self, vault_path: str):
        """
        Initialize Briefing Generator.
        
        Args:
            vault_path: Path to the Obsidian vault
        """
        self.vault_path = Path(vault_path)
        self.logs = self.vault_path / 'Logs'
        self.done = self.vault_path / 'Done'
        self.plans = self.vault_path / 'Plans'
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.briefings = self.vault_path / 'Briefings'
        
        # Ensure directories exist
        self.briefings.mkdir(exist_ok=True, parents=True)
        self.logs.mkdir(exist_ok=True, parents=True)
        
        # Load business goals
        self.business_goals = self._load_business_goals()
    
    def _load_business_goals(self) -> Dict:
        """Load business goals from Business_Goals.md."""
        goals_path = self.vault_path / 'Business_Goals.md'
        
        if not goals_path.exists():
            logger.warning("Business_Goals.md not found, using defaults")
            return self._default_business_goals()
        
        try:
            with open(goals_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse goals from markdown
            goals = self._default_business_goals()
            
            # Extract revenue target
            revenue_match = re.search(r'Monthly goal:?\s*\$?([\d,]+)', content, re.IGNORECASE)
            if revenue_match:
                goals['monthly_revenue_target'] = float(revenue_match.group(1).replace(',', ''))
            
            # Extract metrics
            goals['raw_content'] = content
            
            return goals
            
        except Exception as e:
            logger.error(f"Error loading business goals: {e}")
            return self._default_business_goals()
    
    def _default_business_goals(self) -> Dict:
        """Default business goals."""
        return {
            'monthly_revenue_target': 10000.0,
            'client_response_time_hours': 24,
            'invoice_payment_rate_target': 0.90,
            'software_budget_monthly': 500.0
        }
    
    def generate_daily_briefing(self) -> Optional[Path]:
        """
        Generate daily CEO briefing.
        
        Returns:
            Path to generated briefing file
        """
        try:
            today = datetime.now()
            briefing_date = today.strftime('%Y-%m-%d')
            briefing_day = today.strftime('%A')
            
            # Gather data
            completed_tasks = self._get_completed_tasks(hours=24)
            revenue_data = self._get_revenue_data(days=1)
            pending_items = self._get_pending_items()
            
            # Generate briefing content
            content = self._format_daily_briefing(
                date=briefing_date,
                day=briefing_day,
                completed_tasks=completed_tasks,
                revenue_data=revenue_data,
                pending_items=pending_items
            )
            
            # Save briefing
            filename = f"{briefing_date}_{briefing_day}_Daily_Briefing.md"
            filepath = self.briefings / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Generated daily briefing: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error generating daily briefing: {e}")
            return None
    
    def generate_weekly_briefing(self) -> Optional[Path]:
        """
        Generate weekly CEO briefing (comprehensive audit).
        
        Returns:
            Path to generated briefing file
        """
        try:
            today = datetime.now()
            week_start = today - timedelta(days=today.weekday())
            week_end = week_start + timedelta(days=6)
            
            # Gather data
            completed_tasks = self._get_completed_tasks(days=7)
            revenue_data = self._get_revenue_data(days=7)
            pending_items = self._get_pending_items()
            bottlenecks = self._identify_bottlenecks()
            suggestions = self._generate_suggestions()
            
            # Calculate weekly metrics
            weekly_revenue = revenue_data.get('total', 0)
            mtd_revenue = self._get_revenue_data(days=today.day).get('total', 0)
            revenue_target = self.business_goals.get('monthly_revenue_target', 10000)
            revenue_progress = (mtd_revenue / revenue_target * 100) if revenue_target > 0 else 0
            
            # Generate briefing content
            content = self._format_weekly_briefing(
                week_start=week_start.strftime('%Y-%m-%d'),
                week_end=week_end.strftime('%Y-%m-%d'),
                completed_tasks=completed_tasks,
                revenue_data={
                    'weekly': weekly_revenue,
                    'mtd': mtd_revenue,
                    'target': revenue_target,
                    'progress': revenue_progress
                },
                pending_items=pending_items,
                bottlenecks=bottlenecks,
                suggestions=suggestions
            )
            
            # Save briefing
            filename = f"{today.strftime('%Y-%m-%d')}_Weekly_CEO_Briefing.md"
            filepath = self.briefings / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Generated weekly briefing: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error generating weekly briefing: {e}")
            return None
    
    def _get_completed_tasks(self, hours: int = 0, days: int = 0) -> List[Dict]:
        """Get completed tasks from Done folder."""
        tasks = []
        
        # Calculate cutoff time
        if hours > 0:
            cutoff = datetime.now() - timedelta(hours=hours)
        elif days > 0:
            cutoff = datetime.now() - timedelta(days=days)
        else:
            cutoff = datetime.now() - timedelta(days=1)
        
        # Scan Done folder
        done_files = list(self.done.glob("*.md"))
        
        for filepath in done_files:
            try:
                # Get file modification time
                mtime = datetime.fromtimestamp(filepath.stat().st_mtime)
                
                if mtime >= cutoff:
                    # Extract task info
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    metadata = self._extract_frontmatter(content)
                    
                    tasks.append({
                        'file': filepath.name,
                        'type': metadata.get('type', 'unknown'),
                        'completed_at': mtime.isoformat(),
                        'summary': self._get_summary(content)
                    })
                    
            except Exception as e:
                logger.error(f"Error reading done file {filepath}: {e}")
        
        return tasks
    
    def _get_revenue_data(self, days: int = 7) -> Dict:
        """Get revenue data from logs."""
        revenue = {
            'total': 0.0,
            'transactions': [],
            'by_type': {}
        }
        
        # Scan payment logs
        log_files = list(self.logs.glob("payments_*.json"))
        
        cutoff = datetime.now() - timedelta(days=days)
        
        for log_file in log_files:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
                
                for entry in logs:
                    entry_time = datetime.fromisoformat(entry.get('timestamp', ''))
                    
                    if entry_time >= cutoff and entry.get('status') == 'approved':
                        amount = float(entry.get('amount', 0))
                        revenue['total'] += amount
                        revenue['transactions'].append(entry)
                        
                        # Categorize
                        tx_type = entry.get('type', 'payment')
                        revenue['by_type'][tx_type] = revenue['by_type'].get(tx_type, 0) + amount
                        
            except Exception as e:
                logger.error(f"Error reading revenue log {log_file}: {e}")
        
        return revenue
    
    def _get_pending_items(self) -> Dict:
        """Get pending items from various folders."""
        pending = {
            'needs_action': [],
            'approval': [],
            'plans': []
        }
        
        # Check Needs_Action
        for filepath in self.needs_action.glob("*.md"):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                metadata = self._extract_frontmatter(content)
                
                pending['needs_action'].append({
                    'file': filepath.name,
                    'type': metadata.get('type', 'unknown'),
                    'priority': metadata.get('priority', 'medium')
                })
            except:
                pass
        
        # Check Pending_Approval
        for filepath in self.pending_approval.glob("*.md"):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                metadata = self._extract_frontmatter(content)
                
                pending['approval'].append({
                    'file': filepath.name,
                    'type': metadata.get('action_type', 'unknown'),
                    'created': metadata.get('created', '')
                })
            except:
                pass
        
        return pending
    
    def _identify_bottlenecks(self) -> List[Dict]:
        """Identify bottlenecks from task completion times."""
        bottlenecks = []
        
        # Analyze plans vs done
        plan_files = list(self.plans.glob("*.md"))
        
        for filepath in plan_files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                metadata = self._extract_frontmatter(content)
                created = metadata.get('created', '')
                status = metadata.get('status', '')
                
                # Check if still pending
                if status == 'pending':
                    try:
                        created_time = datetime.fromisoformat(created)
                        age_hours = (datetime.now() - created_time).total_seconds() / 3600
                        
                        if age_hours > 24:
                            bottlenecks.append({
                                'task': filepath.name,
                                'age_hours': round(age_hours, 1),
                                'type': metadata.get('task_type', 'unknown'),
                                'issue': f"Pending for {age_hours:.1f} hours"
                            })
                    except:
                        pass
                        
            except Exception as e:
                logger.error(f"Error analyzing plan {filepath}: {e}")
        
        return bottlenecks
    
    def _generate_suggestions(self) -> List[Dict]:
        """Generate proactive suggestions."""
        suggestions = []
        
        # Check for expired approvals
        for filepath in self.pending_approval.glob("*.md"):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                metadata = self._extract_frontmatter(content)
                
                expires = metadata.get('expires', '')
                if expires:
                    try:
                        expiry = datetime.fromisoformat(expires)
                        if datetime.now() > expiry:
                            suggestions.append({
                                'type': 'expired_approval',
                                'priority': 'high',
                                'message': f"Approval expired: {filepath.name}",
                                'action': 'Review and renew or reject'
                            })
                    except:
                        pass
            except:
                pass
        
        # Check pending approvals count
        pending_count = len(list(self.pending_approval.glob("*.md")))
        if pending_count > 10:
            suggestions.append({
                'type': 'backlog_warning',
                'priority': 'medium',
                'message': f"{pending_count} items pending approval",
                'action': 'Review approval backlog'
            })
        
        # Check for high-priority items in Needs_Action
        for filepath in self.needs_action.glob("*.md"):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                metadata = self._extract_frontmatter(content)
                
                if metadata.get('priority') == 'high':
                    suggestions.append({
                        'type': 'high_priority_item',
                        'priority': 'high',
                        'message': f"High priority item: {filepath.name}",
                        'action': 'Process immediately'
                    })
            except:
                pass
        
        return suggestions
    
    def _extract_frontmatter(self, content: str) -> Dict:
        """Extract YAML frontmatter."""
        metadata = {}
        
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if frontmatter_match:
            frontmatter = frontmatter_match.group(1)
            for line in frontmatter.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    metadata[key.strip()] = value.strip()
        
        return metadata
    
    def _get_summary(self, content: str, max_length: int = 200) -> str:
        """Get content summary."""
        # Remove frontmatter
        content = re.sub(r'^---\n.*?\n---', '', content, flags=re.DOTALL)
        
        # Get first meaningful text
        lines = [l.strip() for l in content.split('\n') if l.strip() and not l.startswith('#')]
        
        if lines:
            summary = ' '.join(lines[:3])
            return summary[:max_length] + ('...' if len(summary) > max_length else '')
        
        return "No summary available"
    
    def _format_daily_briefing(self, date: str, day: str,
                               completed_tasks: List[Dict],
                               revenue_data: Dict,
                               pending_items: Dict) -> str:
        """Format daily briefing content."""
        return f"""---
type: daily_briefing
date: {date}
day: {day}
generated: {datetime.now().isoformat()}
---

# Daily Briefing - {day}, {date}

## Executive Summary
Good morning! Here's your daily business overview.

## Revenue (Last 24 Hours)
- **Total**: ${revenue_data.get('total', 0):.2f}
- **Transactions**: {len(revenue_data.get('transactions', []))}

## Completed Tasks
{len(completed_tasks)} tasks completed in the last 24 hours.

{self._format_task_list(completed_tasks[:10])}

## Pending Items
- **Needs Action**: {len(pending_items.get('needs_action', []))}
- **Pending Approval**: {len(pending_items.get('approval', []))}

## Today's Priorities
{self._generate_priorities(pending_items)}

---
*Generated by AI Employee at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    def _format_weekly_briefing(self, week_start: str, week_end: str,
                                completed_tasks: List[Dict],
                                revenue_data: Dict,
                                pending_items: Dict,
                                bottlenecks: List[Dict],
                                suggestions: List[Dict]) -> str:
        """Format weekly briefing content."""
        return f"""---
type: weekly_briefing
period_start: {week_start}
period_end: {week_end}
generated: {datetime.now().isoformat()}
---

# Weekly CEO Briefing

## Period: {week_start} to {week_end}

## Executive Summary
{self._generate_executive_summary(revenue_data, bottlenecks)}

## Revenue Report

### This Week
- **Revenue**: ${revenue_data.get('weekly', 0):.2f}

### Month-to-Date
- **Revenue**: ${revenue_data.get('mtd', 0):.2f}
- **Target**: ${revenue_data.get('target', 0):.2f}
- **Progress**: {revenue_data.get('progress', 0):.1f}%

### Trend
{self._generate_revenue_trend(revenue_data)}

## Completed Tasks
{len(completed_tasks)} tasks completed this week.

{self._format_task_list(completed_tasks[:15])}

## Bottlenecks Identified
{self._format_bottlenecks(bottlenecks)}

## Pending Items
- **Needs Action**: {len(pending_items.get('needs_action', []))}
- **Pending Approval**: {len(pending_items.get('approval', []))}

## Proactive Suggestions
{self._format_suggestions(suggestions)}

## Upcoming Deadlines
{self._generate_deadlines()}

---
*Generated by AI Employee at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*

## Action Items for Human
{self._generate_action_items(pending_items, suggestions)}
"""
    
    def _format_task_list(self, tasks: List[Dict]) -> str:
        """Format task list for briefing."""
        if not tasks:
            return "_No tasks completed in this period._"
        
        lines = []
        for task in tasks:
            task_type = task.get('type', 'task')
            summary = task.get('summary', 'Unknown task')[:80]
            completed = task.get('completed_at', '')[:10]
            lines.append(f"- [{task_type}] {summary}... ({completed})")
        
        return "\n".join(lines)
    
    def _format_bottlenecks(self, bottlenecks: List[Dict]) -> str:
        """Format bottlenecks section."""
        if not bottlenecks:
            return "_No bottlenecks identified. Great job!_"
        
        lines = ["| Task | Age | Issue |", "|------|-----|-------|"]
        for b in bottlenecks[:5]:
            lines.append(f"| {b['task'][:30]} | {b['age_hours']}h | {b['issue']} |")
        
        return "\n".join(lines)
    
    def _format_suggestions(self, suggestions: List[Dict]) -> str:
        """Format suggestions section."""
        if not suggestions:
            return "_No immediate actions required._"
        
        lines = []
        for s in suggestions[:5]:
            priority_icon = "⚠️" if s['priority'] == 'high' else "💡"
            lines.append(f"{priority_icon} **{s['type'].replace('_', ' ').title()}**: {s['message']}")
            lines.append(f"   → Action: {s['action']}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _generate_executive_summary(self, revenue_data: Dict, bottlenecks: List[Dict]) -> str:
        """Generate executive summary text."""
        revenue = revenue_data.get('weekly', 0)
        target = revenue_data.get('target', 10000)
        progress = revenue_data.get('progress', 0)
        
        if revenue > target * 0.25:  # More than 25% of monthly target in a week
            summary = "Strong revenue performance this week!"
        elif revenue > 0:
            summary = "Steady progress with revenue generation."
        else:
            summary = "No revenue recorded this week. Focus on lead generation."
        
        if len(bottlenecks) > 3:
            summary += f" However, {len(bottlenecks)} bottlenecks need attention."
        
        return summary
    
    def _generate_revenue_trend(self, revenue_data: Dict) -> str:
        """Generate revenue trend analysis."""
        progress = revenue_data.get('progress', 0)
        
        if progress >= 100:
            return "🎯 **On Track**: Exceeded monthly target!"
        elif progress >= 75:
            return "✅ **On Track**: Good progress toward target"
        elif progress >= 50:
            return "⚠️ **Behind**: Need to accelerate revenue generation"
        else:
            return "🔴 **At Risk**: Significant catch-up needed"
    
    def _generate_priorities(self, pending_items: Dict) -> str:
        """Generate today's priorities."""
        priorities = []
        
        # High priority items first
        for item in pending_items.get('needs_action', []):
            if item.get('priority') == 'high':
                priorities.append(f"- ⚡ **HIGH**: {item['file']}")
        
        # Approval items
        for item in pending_items.get('approval', [])[:3]:
            priorities.append(f"- ⏳ **APPROVAL**: {item['file']}")
        
        if not priorities:
            return "- No high-priority items. Continue with regular tasks."
        
        return "\n".join(priorities)
    
    def _generate_deadlines(self) -> str:
        """Generate upcoming deadlines section."""
        # This would integrate with calendar
        return "_No upcoming deadlines tracked. Add deadlines to Business_Goals.md_"
    
    def _generate_action_items(self, pending_items: Dict, suggestions: List[Dict]) -> str:
        """Generate action items for human."""
        items = []
        
        # Approval backlog
        approval_count = len(pending_items.get('approval', []))
        if approval_count > 0:
            items.append(f"- [ ] Review {approval_count} pending approval(s)")
        
        # High priority suggestions
        for s in suggestions:
            if s['priority'] == 'high':
                items.append(f"- [ ] {s['action']}: {s['message']}")
        
        if not items:
            return "_No immediate action items. System running smoothly!_"
        
        return "\n".join(items)


# Main entry point
if __name__ == "__main__":
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(description='CEO Briefing Generator')
    parser.add_argument('vault_path', nargs='?', default='.', help='Path to vault')
    parser.add_argument('--weekly', action='store_true', help='Generate weekly briefing')
    parser.add_argument('--daily', action='store_true', help='Generate daily briefing')
    
    args = parser.parse_args()
    
    generator = CEOBriefingGenerator(args.vault_path)
    
    if args.weekly:
        print("\n=== Generating Weekly CEO Briefing ===\n")
        filepath = generator.generate_weekly_briefing()
        if filepath:
            print(f"✓ Weekly briefing generated: {filepath}")
    else:
        print("\n=== Generating Daily CEO Briefing ===\n")
        filepath = generator.generate_daily_briefing()
        if filepath:
            print(f"✓ Daily briefing generated: {filepath}")
    
    print("\nBriefing generation complete!")

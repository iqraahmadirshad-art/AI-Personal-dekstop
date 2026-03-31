"""
Scheduler Module for AI Employee - Silver Tier

Handles scheduled operations via cron (Linux/Mac) or Task Scheduler (Windows).
Supports recurring tasks like daily briefings, weekly audits, and periodic checks.

This implements the "Continuous vs. Scheduled Operations" from the hackathon document.
"""

import os
import sys
import logging
import json
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)

class AIScheduler:
    """
    Scheduler for AI Employee tasks.
    
    Supports:
    - Windows Task Scheduler integration
    - Cron job generation (Linux/Mac)
    - Internal task scheduling
    - Recurring task management
    """
    
    def __init__(self, vault_path: str, orchestrator_path: Optional[str] = None):
        """
        Initialize Scheduler.
        
        Args:
            vault_path: Path to the Obsidian vault
            orchestrator_path: Path to orchestrator.py script
        """
        self.vault_path = Path(vault_path)
        self.orchestrator_path = Path(orchestrator_path) if orchestrator_path else self.vault_path / 'orchestrator.py'
        self.logs = self.vault_path / 'Logs'
        self.scripts = self.vault_path / 'skills'
        
        # Ensure directories exist
        self.logs.mkdir(exist_ok=True, parents=True)
        
        # Define scheduled tasks
        self.scheduled_tasks = self._define_scheduled_tasks()
        
        # Platform detection
        self.is_windows = sys.platform == 'win32'
        self.is_linux = sys.platform == 'linux'
        self.is_mac = sys.platform == 'darwin'
    
    def _define_scheduled_tasks(self) -> List[Dict]:
        """Define all scheduled tasks."""
        python_exe = sys.executable
        
        return [
            {
                'name': 'Daily Briefing',
                'description': 'Generate daily CEO briefing at 8:00 AM',
                'script': str(self.scripts / 'generate_briefing.py'),
                'schedule': {
                    'type': 'daily',
                    'time': '08:00'
                },
                'enabled': True
            },
            {
                'name': 'Gmail Watcher',
                'description': 'Monitor Gmail for new messages',
                'script': str(self.scripts / 'gmail_watcher.py'),
                'schedule': {
                    'type': 'continuous',
                    'interval_seconds': 120
                },
                'enabled': True
            },
            {
                'name': 'WhatsApp Watcher',
                'description': 'Monitor WhatsApp for new messages',
                'script': str(self.scripts / 'whatsapp_watcher.py'),
                'schedule': {
                    'type': 'continuous',
                    'interval_seconds': 30
                },
                'enabled': True
            },
            {
                'name': 'LinkedIn Watcher',
                'description': 'Monitor and post to LinkedIn',
                'script': str(self.scripts / 'linkedin_watcher.py'),
                'schedule': {
                    'type': 'continuous',
                    'interval_seconds': 300
                },
                'enabled': True
            },
            {
                'name': 'Weekly Business Audit',
                'description': 'Generate weekly business audit and CEO briefing',
                'script': str(self.scripts / 'generate_briefing.py'),
                'arguments': ['--weekly'],
                'schedule': {
                    'type': 'weekly',
                    'day': 'sunday',
                    'time': '20:00'
                },
                'enabled': True
            },
            {
                'name': 'Approval Processor',
                'description': 'Process approved actions',
                'script': str(self.scripts / 'approval_workflow.py'),
                'schedule': {
                    'type': 'hourly',
                    'minute': 0
                },
                'enabled': True
            },
            {
                'name': 'Orchestrator',
                'description': 'Main orchestration cycle',
                'script': str(self.orchestrator_path),
                'schedule': {
                    'type': 'continuous',
                    'interval_seconds': 30
                },
                'enabled': True
            }
        ]
    
    def install_all_tasks(self) -> Dict:
        """
        Install all scheduled tasks based on platform.
        
        Returns:
            Dictionary with installation results
        """
        results = {
            'success': 0,
            'failed': 0,
            'details': []
        }
        
        if self.is_windows:
            return self._install_windows_tasks()
        elif self.is_linux or self.is_mac:
            return self._install_cron_tasks()
        else:
            return {
                'success': 0,
                'failed': 0,
                'error': f'Unsupported platform: {sys.platform}'
            }
    
    def _install_windows_tasks(self) -> Dict:
        """Install tasks using Windows Task Scheduler."""
        results = {
            'success': 0,
            'failed': 0,
            'details': []
        }
        
        for task in self.scheduled_tasks:
            if not task.get('enabled', True):
                continue
            
            try:
                task_name = f"AI_Employee_{task['name'].replace(' ', '_')}"
                
                # Create XML for task scheduler
                xml_content = self._create_windows_task_xml(task)
                
                # Save XML to temp file
                temp_xml = self.logs / f"{task_name}.xml"
                with open(temp_xml, 'w', encoding='utf-8') as f:
                    f.write(xml_content)
                
                # Register task with schtasks
                cmd = [
                    'schtasks', '/Create',
                    '/TN', task_name,
                    '/XML', str(temp_xml),
                    '/F'  # Force overwrite if exists
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode == 0:
                    results['success'] += 1
                    results['details'].append({
                        'task': task['name'],
                        'status': 'installed',
                        'message': 'Task registered successfully'
                    })
                    logger.info(f"Installed Windows task: {task_name}")
                else:
                    results['failed'] += 1
                    results['details'].append({
                        'task': task['name'],
                        'status': 'failed',
                        'message': result.stderr
                    })
                    logger.error(f"Failed to install task {task_name}: {result.stderr}")
                
            except Exception as e:
                results['failed'] += 1
                results['details'].append({
                    'task': task['name'],
                    'status': 'error',
                    'message': str(e)
                })
                logger.error(f"Error installing task {task['name']}: {e}")
        
        return results
    
    def _create_windows_task_xml(self, task: Dict) -> str:
        """Create XML definition for Windows Task Scheduler."""
        task_name = task['name'].replace(' ', '_')
        script = task['script']
        arguments = ' '.join(task.get('arguments', []))
        vault_path = str(self.vault_path)
        
        # Get schedule settings
        schedule = task['schedule']
        schedule_type = schedule.get('type', 'daily')
        
        # Build trigger XML based on schedule type
        if schedule_type == 'daily':
            time_parts = schedule.get('time', '08:00').split(':')
            start_boundary = datetime.now().replace(
                hour=int(time_parts[0]),
                minute=int(time_parts[1]),
                second=0
            ).strftime('%Y-%m-%dT%H:%M:%S')
            
            trigger_xml = f"""
            <CalendarTrigger>
                <StartBoundary>{start_boundary}</StartBoundary>
                <Enabled>true</Enabled>
                <ScheduleByDay>
                    <DaysInterval>1</DaysInterval>
                </ScheduleByDay>
            </CalendarTrigger>
            """
        elif schedule_type == 'weekly':
            day = schedule.get('day', 'sunday').lower()
            time_parts = schedule.get('time', '20:00').split(':')
            
            day_map = {
                'sunday': 7, 'monday': 1, 'tuesday': 2, 'wednesday': 3,
                'thursday': 4, 'friday': 5, 'saturday': 6
            }
            days_of_week = day_map.get(day, 7)
            
            start_boundary = datetime.now().replace(
                hour=int(time_parts[0]),
                minute=int(time_parts[1]),
                second=0
            ).strftime('%Y-%m-%dT%H:%M:%S')
            
            trigger_xml = f"""
            <CalendarTrigger>
                <StartBoundary>{start_boundary}</StartBoundary>
                <Enabled>true</Enabled>
                <ScheduleByWeek>
                    <DaysOfWeek>
                        <Day{days_of_week} />
                    </DaysOfWeek>
                    <WeeksInterval>1</WeeksInterval>
                </ScheduleByWeek>
            </CalendarTrigger>
            """
        elif schedule_type == 'hourly':
            minute = schedule.get('minute', 0)
            trigger_xml = f"""
            <CalendarTrigger>
                <Repetition>
                    <Interval>PT1H</Interval>
                    <StopAtDurationEnd>false</StopAtDurationEnd>
                </Repetition>
                <StartBoundary>{datetime.now().strftime('%Y-%m-%dT%H:%M:00')}</StartBoundary>
                <Enabled>true</Enabled>
            </CalendarTrigger>
            """
        else:
            # For continuous tasks, use 5-minute interval
            trigger_xml = f"""
            <CalendarTrigger>
                <Repetition>
                    <Interval>PT5M</Interval>
                    <StopAtDurationEnd>false</StopAtDurationEnd>
                </Repetition>
                <StartBoundary>{datetime.now().strftime('%Y-%m-%dT%H:%M:00')}</StartBoundary>
                <Enabled>true</Enabled>
            </CalendarTrigger>
            """
        
        # Create full XML
        xml_content = f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
    <RegistrationInfo>
        <Description>{task['description']}</Description>
    </RegistrationInfo>
    <Triggers>
        {trigger_xml}
    </Triggers>
    <Principals>
        <Principal id="Author">
            <LogonType>InteractiveToken</LogonType>
            <RunLevel>HighestAvailable</RunLevel>
        </Principal>
    </Principals>
    <Settings>
        <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
        <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
        <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
        <AllowHardTerminate>true</AllowHardTerminate>
        <StartWhenAvailable>true</StartWhenAvailable>
        <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
        <IdleSettings>
            <StopOnIdleEnd>false</StopOnIdleEnd>
            <RestartOnIdle>false</RestartOnIdle>
        </IdleSettings>
        <AllowStartOnDemand>true</AllowStartOnDemand>
        <Enabled>true</Enabled>
        <Hidden>false</Hidden>
        <RunOnlyIfIdle>false</RunOnlyIfIdle>
        <WakeToRun>true</WakeToRun>
        <ExecutionTimeLimit>PT1H</ExecutionTimeLimit>
        <Priority>7</Priority>
    </Settings>
    <Actions Context="Author">
        <Exec>
            <Command>{sys.executable}</Command>
            <Arguments>"{script}" "{vault_path}" {arguments}</Arguments>
            <WorkingDirectory>{str(self.vault_path)}</WorkingDirectory>
        </Exec>
    </Actions>
</Task>
"""
        return xml_content
    
    def _install_cron_tasks(self) -> Dict:
        """Install tasks using cron (Linux/Mac)."""
        results = {
            'success': 0,
            'failed': 0,
            'details': []
        }
        
        cron_entries = []
        
        for task in self.scheduled_tasks:
            if not task.get('enabled', True):
                continue
            
            try:
                script = task['script']
                arguments = ' '.join(task.get('arguments', []))
                vault_path = str(self.vault_path)
                log_file = self.logs / f"{task['name'].replace(' ', '_')}.log"
                
                # Build cron schedule
                schedule = task['schedule']
                schedule_type = schedule.get('type', 'daily')
                
                if schedule_type == 'daily':
                    time_parts = schedule.get('time', '08:00').split(':')
                    cron_schedule = f"{int(time_parts[1])} {int(time_parts[0])} * * *"
                elif schedule_type == 'weekly':
                    day = schedule.get('day', 'sunday').lower()
                    time_parts = schedule.get('time', '20:00').split(':')
                    day_map = {'sunday': 0, 'monday': 1, 'tuesday': 2, 'wednesday': 3,
                              'thursday': 4, 'friday': 5, 'saturday': 6}
                    cron_schedule = f"{int(time_parts[1])} {int(time_parts[0])} * * {day_map.get(day, 0)}"
                elif schedule_type == 'hourly':
                    minute = schedule.get('minute', 0)
                    cron_schedule = f"{minute} * * * *"
                else:
                    # Continuous tasks - run every 5 minutes
                    cron_schedule = "*/5 * * * *"
                
                # Create cron entry
                command = f"{sys.executable} \"{script}\" \"{vault_path}\" {arguments} >> \"{log_file}\" 2>&1"
                cron_entry = f"{cron_schedule} {command}"
                cron_entries.append(cron_entry)
                
                results['success'] += 1
                results['details'].append({
                    'task': task['name'],
                    'status': 'generated',
                    'cron': cron_schedule,
                    'command': command
                })
                
            except Exception as e:
                results['failed'] += 1
                results['details'].append({
                    'task': task['name'],
                    'status': 'error',
                    'message': str(e)
                })
        
        # Generate crontab file
        crontab_content = "# AI Employee Scheduled Tasks\n"
        crontab_content += f"# Generated: {datetime.now().isoformat()}\n\n"
        
        # Add PATH
        crontab_content += "PATH=/usr/local/bin:/usr/bin:/bin:/usr/local/sbin:/usr/sbin:/sbin\n\n"
        
        # Add all cron entries
        for entry in cron_entries:
            crontab_content += f"{entry}\n"
        
        # Save crontab file
        crontab_file = self.logs / 'ai_employee_crontab.txt'
        with open(crontab_file, 'w') as f:
            f.write(crontab_content)
        
        results['crontab_file'] = str(crontab_file)
        results['install_instructions'] = f"Run: crontab {crontab_file}"
        
        logger.info(f"Generated crontab file: {crontab_file}")
        
        return results
    
    def uninstall_all_tasks(self) -> Dict:
        """Remove all scheduled tasks."""
        results = {
            'success': 0,
            'failed': 0,
            'details': []
        }
        
        if self.is_windows:
            # Remove Windows tasks
            for task in self.scheduled_tasks:
                task_name = f"AI_Employee_{task['name'].replace(' ', '_')}"
                
                try:
                    cmd = ['schtasks', '/Delete', '/TN', task_name, '/F']
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        results['success'] += 1
                        results['details'].append({
                            'task': task_name,
                            'status': 'removed'
                        })
                    else:
                        results['failed'] += 1
                        results['details'].append({
                            'task': task_name,
                            'status': 'not_found'
                        })
                        
                except Exception as e:
                    results['failed'] += 1
                    results['details'].append({
                        'task': task_name,
                        'status': 'error',
                        'message': str(e)
                    })
        
        elif self.is_linux or self.is_mac:
            # Clear crontab
            try:
                subprocess.run(['crontab', '-r'], capture_output=True)
                results['success'] += 1
                results['details'].append({
                    'status': 'crontab_cleared'
                })
            except Exception as e:
                results['failed'] += 1
                results['details'].append({
                    'status': 'error',
                    'message': str(e)
                })
        
        return results
    
    def get_task_status(self) -> List[Dict]:
        """Get status of all scheduled tasks."""
        status_list = []
        
        for task in self.scheduled_tasks:
            status = {
                'name': task['name'],
                'description': task['description'],
                'enabled': task.get('enabled', True),
                'schedule': task['schedule'],
                'script': task['script']
            }
            
            # Check if script exists
            script_path = Path(task['script'])
            status['script_exists'] = script_path.exists()
            
            status_list.append(status)
        
        return status_list
    
    def run_scheduled_task(self, task_name: str) -> Dict:
        """
        Manually run a scheduled task.
        
        Args:
            task_name: Name of task to run
            
        Returns:
            Dictionary with execution results
        """
        # Find task
        task = next((t for t in self.scheduled_tasks if t['name'] == task_name), None)
        
        if not task:
            return {
                'success': False,
                'error': f'Task not found: {task_name}'
            }
        
        try:
            script = task['script']
            arguments = task.get('arguments', [])
            vault_path = str(self.vault_path)
            
            cmd = [sys.executable, script, vault_path] + arguments
            
            logger.info(f"Running scheduled task: {task_name}")
            logger.info(f"Command: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
            
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': 'Task execution timed out'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }


# Main entry point
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Employee Scheduler')
    parser.add_argument('vault_path', nargs='?', default='.', help='Path to vault')
    parser.add_argument('--install', action='store_true', help='Install scheduled tasks')
    parser.add_argument('--uninstall', action='store_true', help='Remove scheduled tasks')
    parser.add_argument('--status', action='store_true', help='Show task status')
    parser.add_argument('--run', type=str, help='Run specific task')
    parser.add_argument('--orchestrator', type=str, help='Path to orchestrator.py')
    
    args = parser.parse_args()
    
    scheduler = AIScheduler(args.vault_path, args.orchestrator)
    
    if args.install:
        print("\n=== Installing Scheduled Tasks ===\n")
        results = scheduler.install_all_tasks()
        print(f"Success: {results['success']}")
        print(f"Failed: {results['failed']}")
        for detail in results.get('details', []):
            print(f"  - {detail.get('task', 'Unknown')}: {detail.get('status', 'unknown')}")
        if 'install_instructions' in results:
            print(f"\nInstructions: {results['install_instructions']}")
    
    elif args.uninstall:
        print("\n=== Uninstalling Scheduled Tasks ===\n")
        results = scheduler.uninstall_all_tasks()
        print(f"Removed: {results['success']}")
        print(f"Failed: {results['failed']}")
    
    elif args.status:
        print("\n=== Scheduled Tasks Status ===\n")
        tasks = scheduler.get_task_status()
        for task in tasks:
            status_icon = "✓" if task['script_exists'] else "✗"
            enabled_icon = "🟢" if task['enabled'] else "🔴"
            print(f"{status_icon} {enabled_icon} {task['name']}")
            print(f"   {task['description']}")
            print(f"   Schedule: {task['schedule']}")
            print()
    
    elif args.run:
        print(f"\n=== Running Task: {args.run} ===\n")
        result = scheduler.run_scheduled_task(args.run)
        if result['success']:
            print("✓ Task completed successfully")
            if result.get('stdout'):
                print(f"Output:\n{result['stdout']}")
        else:
            print(f"✗ Task failed: {result.get('error', 'Unknown error')}")
            if result.get('stderr'):
                print(f"Error:\n{result['stderr']}")
    
    else:
        parser.print_help()

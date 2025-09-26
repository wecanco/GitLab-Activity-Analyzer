#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import json
import os
from datetime import datetime, timedelta
import re
from collections import defaultdict
import argparse
import sys
from urllib.parse import quote
from dotenv import load_dotenv


class GitLabAnalyzer:
    def __init__(self, gitlab_url=None, token=None, username=None):
        """
        Initialize GitLab analyzer
        Loads configuration from environment variables if not provided
        """
        # Load environment variables
        load_dotenv()

        self.gitlab_url = (gitlab_url or os.getenv('GITLAB_URL', 'https://gitlab.com')).rstrip('/')
        self.token = token or os.getenv('GITLAB_TOKEN')
        self.username = username or os.getenv('GITLAB_USERNAME')

        if not all([self.gitlab_url, self.token, self.username]):
            raise ValueError("Missing required configuration. Check .env file or command line arguments.")

        self.headers = {
            'Private-Token': self.token,
            'Content-Type': 'application/json'
        }

    def get_user_id(self):
        """Get user ID from username"""
        url = f"{self.gitlab_url}/api/v4/users"
        params = {'username': self.username}

        response = requests.get(url, headers=self.headers, params=params)

        if response.status_code != 200:
            raise Exception(f"Failed to get user ID: {response.status_code}")

        users = response.json()
        if not users:
            raise Exception(f"User '{self.username}' not found")

        return users[0]['id']

    def get_all_accessible_projects(self):
        """Get all projects where user has contributed or has access"""
        projects = []

        # Get projects where user is a member
        member_projects = self.get_member_projects()
        projects.extend(member_projects)

        # Get projects where user has contributed (via events)
        contrib_projects = self.get_contribution_projects()
        projects.extend(contrib_projects)

        # Remove duplicates
        unique_projects = {}
        for project in projects:
            unique_projects[project['id']] = project

        return list(unique_projects.values())

    def get_member_projects(self):
        """Get projects where user is a direct member"""
        url = f"{self.gitlab_url}/api/v4/projects"
        params = {'membership': 'true', 'per_page': 100, 'simple': 'true'}

        projects = []
        page = 1

        while True:
            params['page'] = page
            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code != 200:
                print(f"Warning: Failed to get member projects: {response.status_code}")
                break

            page_projects = response.json()
            if not page_projects:
                break

            projects.extend(page_projects)
            page += 1

        return projects

    def get_contribution_projects(self):
        """Get projects where user has contributed via events API"""
        try:
            user_id = self.get_user_id()
            url = f"{self.gitlab_url}/api/v4/users/{user_id}/events"
            params = {'per_page': 100, 'action': 'pushed'}

            projects = {}
            page = 1

            while page <= 10:  # Limit to avoid too many requests
                params['page'] = page
                response = requests.get(url, headers=self.headers, params=params)

                if response.status_code != 200:
                    break

                events = response.json()
                if not events:
                    break

                for event in events:
                    if 'project_id' in event and 'project' in event:
                        project_info = event['project']
                        projects[project_info['id']] = project_info

                page += 1

            return list(projects.values())
        except Exception as e:
            print(f"Warning: Could not get contribution projects: {e}")
            return []

    def get_commits_in_range(self, project_id, start_date, end_date):
        """Get commits for a project in date range"""
        url = f"{self.gitlab_url}/api/v4/projects/{project_id}/repository/commits"

        params = {
            'author': self.username,
            'since': start_date.isoformat(),
            'until': end_date.isoformat(),
            'per_page': 100
        }

        commits = []
        page = 1

        while True:
            params['page'] = page
            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code != 200:
                break

            page_commits = response.json()
            if not page_commits:
                break

            # Filter commits by author email as additional verification
            for commit in page_commits:
                if commit['author_email'] and self.username.lower() in commit['author_email'].lower():
                    commits.append(commit)
                elif commit['author_name'] and self.username.lower() in commit['author_name'].lower():
                    commits.append(commit)

            page += 1

        return commits

    def get_commit_details(self, project_id, commit_sha):
        """Get detailed commit information including diff stats"""
        url = f"{self.gitlab_url}/api/v4/projects/{project_id}/repository/commits/{commit_sha}"

        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            return response.json()
        return None

    def analyze_commit_message(self, message):
        """Analyze commit message to extract task information"""

        categories = {
            'feature': ['feature', 'feat', 'add', 'implement', 'new', 'create'],
            'bugfix': ['fix', 'bug', 'issue', 'error', 'problem', 'resolve'],
            'refactor': ['refactor', 'refac', 'clean', 'improve', 'optimize', 'restructure'],
            'docs': ['doc', 'comment', 'readme', 'documentation', 'docs'],
            'style': ['style', 'format', 'ui', 'css', 'design', 'layout'],
            'test': ['test', 'spec', 'unit', 'integration', 'testing'],
            'config': ['config', 'setup', 'deploy', 'build', 'ci', 'cd'],
            'update': ['update', 'upgrade', 'bump', 'version'],
            'remove': ['remove', 'delete', 'drop', 'cleanup']
        }

        message_lower = message.lower()
        detected_categories = []

        for category, keywords in categories.items():
            if any(keyword in message_lower for keyword in keywords):
                detected_categories.append(category)

        if not detected_categories:
            detected_categories = ['other']

        # Estimate complexity based on message content
        complexity_indicators = {
            'high': ['major', 'complete', 'rewrite', 'architecture', 'significant', 'breaking'],
            'medium': ['update', 'modify', 'change', 'enhance', 'improve', 'refactor'],
            'low': ['minor', 'small', 'quick', 'typo', 'format', 'fix']
        }

        complexity = 'medium'  # default
        for level, indicators in complexity_indicators.items():
            if any(indicator in message_lower for indicator in indicators):
                complexity = level
                break

        return {
            'categories': detected_categories,
            'complexity': complexity
        }

    def estimate_work_time(self, stats, complexity, categories):
        """Estimate work time based on code changes and commit analysis"""

        # Load time estimation settings from environment
        base_minutes_per_line = float(
            os.getenv('TIME_BASE_MINUTES_PER_LINE', '0.15'))  # More realistic: ~9 seconds per line
        min_commit_time = int(os.getenv('TIME_MIN_COMMIT_MINUTES', '5'))
        max_commit_time = int(os.getenv('TIME_MAX_COMMIT_MINUTES', '120'))  # 2 hours max per commit

        # Complexity multipliers from environment
        complexity_low = float(os.getenv('TIME_COMPLEXITY_LOW', '0.8'))
        complexity_medium = float(os.getenv('TIME_COMPLEXITY_MEDIUM', '1.0'))
        complexity_high = float(os.getenv('TIME_COMPLEXITY_HIGH', '1.5'))

        # Category multipliers from environment
        category_feature = float(os.getenv('TIME_CATEGORY_FEATURE', '1.3'))
        category_bugfix = float(os.getenv('TIME_CATEGORY_BUGFIX', '1.0'))
        category_refactor = float(os.getenv('TIME_CATEGORY_REFACTOR', '1.2'))
        category_docs = float(os.getenv('TIME_CATEGORY_DOCS', '0.4'))
        category_style = float(os.getenv('TIME_CATEGORY_STYLE', '0.5'))
        category_test = float(os.getenv('TIME_CATEGORY_TEST', '0.8'))
        category_config = float(os.getenv('TIME_CATEGORY_CONFIG', '0.6'))
        category_update = float(os.getenv('TIME_CATEGORY_UPDATE', '0.7'))
        category_remove = float(os.getenv('TIME_CATEGORY_REMOVE', '0.5'))
        category_other = float(os.getenv('TIME_CATEGORY_OTHER', '1.0'))

        # Overhead factor from environment
        overhead_factor = float(os.getenv('TIME_OVERHEAD_FACTOR', '1.2'))  # 20% overhead for thinking/testing

        lines_added = stats.get('additions', 0)
        lines_deleted = stats.get('deletions', 0)
        total_changes = lines_added + lines_deleted

        # Base time estimation
        if total_changes == 0:
            base_time = min_commit_time  # Minimum for any commit
        else:
            base_time = total_changes * base_minutes_per_line

        # Complexity multipliers
        complexity_multipliers = {
            'low': complexity_low,
            'medium': complexity_medium,
            'high': complexity_high
        }

        # Category multipliers
        category_multipliers = {
            'feature': category_feature,
            'bugfix': category_bugfix,
            'refactor': category_refactor,
            'docs': category_docs,
            'style': category_style,
            'test': category_test,
            'config': category_config,
            'update': category_update,
            'remove': category_remove,
            'other': category_other
        }

        complexity_mult = complexity_multipliers.get(complexity, 1.0)

        # Use the average of category multipliers (not max)
        category_mult = sum([category_multipliers.get(cat, 1.0) for cat in categories]) / len(categories)

        estimated_minutes = base_time * complexity_mult * category_mult * overhead_factor

        # Apply bounds
        total_minutes = max(min_commit_time, min(max_commit_time, estimated_minutes))

        return int(total_minutes)

    def analyze_period(self, start_date, end_date):
        """Analyze GitLab activity for the specified period"""

        print(f"Analyzing activity from {start_date.date()} to {end_date.date()}")
        print("Fetching accessible projects...")

        projects = self.get_all_accessible_projects()
        print(f"Found {len(projects)} accessible projects")

        daily_activities = defaultdict(lambda: {
            'commits': [],
            'total_additions': 0,
            'total_deletions': 0,
            'total_time_minutes': 0,
            'categories': defaultdict(int),
            'projects': set()
        })

        projects_with_commits = 0

        for project in projects:
            project_id = project['id']
            project_name = project['name']

            print(f"Analyzing project: {project_name}")

            commits = self.get_commits_in_range(project_id, start_date, end_date)

            if commits:
                projects_with_commits += 1
                print(f"  Found {len(commits)} commits")

            for commit in commits:
                commit_date = datetime.fromisoformat(commit['committed_date'].replace('Z', '+00:00')).date()

                # Get detailed commit info
                commit_details = self.get_commit_details(project_id, commit['id'])
                if not commit_details:
                    continue

                stats = commit_details.get('stats', {})
                message = commit['message']

                # Analyze commit message
                analysis = self.analyze_commit_message(message)

                # Estimate work time
                estimated_time = self.estimate_work_time(
                    stats, analysis['complexity'], analysis['categories']
                )

                # Store daily activity
                day_key = commit_date
                daily_activities[day_key]['commits'].append({
                    'project': project_name,
                    'message': message.split('\n')[0][:100],  # First line, truncated
                    'additions': stats.get('additions', 0),
                    'deletions': stats.get('deletions', 0),
                    'time_estimate': estimated_time,
                    'categories': analysis['categories'],
                    'complexity': analysis['complexity'],
                    'url': commit['web_url']
                })

                daily_activities[day_key]['total_additions'] += stats.get('additions', 0)
                daily_activities[day_key]['total_deletions'] += stats.get('deletions', 0)
                daily_activities[day_key]['total_time_minutes'] += estimated_time
                daily_activities[day_key]['projects'].add(project_name)

                for category in analysis['categories']:
                    daily_activities[day_key]['categories'][category] += 1

        print(f"\nAnalysis complete. Found commits in {projects_with_commits} projects.")
        return daily_activities

    def generate_report(self, daily_activities, output_format='console'):
        """Generate daily activity report"""

        if output_format == 'console':
            self._print_console_report(daily_activities)
        elif output_format == 'json':
            return self._generate_json_report(daily_activities)
        elif output_format == 'markdown':
            return self._generate_markdown_report(daily_activities)

    def _print_console_report(self, daily_activities):
        """Print report to console"""

        print("\n" + "=" * 80)
        print("GitLab Daily Activity Report")
        print("=" * 80)

        sorted_dates = sorted(daily_activities.keys())

        total_time_hours = 0
        total_commits = 0
        total_lines = 0

        for date in sorted_dates:
            activity = daily_activities[date]

            if not activity['commits']:
                continue

            hours = activity['total_time_minutes'] / 60
            total_time_hours += hours
            total_commits += len(activity['commits'])
            total_lines += activity['total_additions'] + activity['total_deletions']

            print(f"\n📅 {date} ({self._get_weekday_name(date)})")
            print("-" * 60)

            print(f"⏱️  Estimated work time: {hours:.1f} hours ({activity['total_time_minutes']} minutes)")
            print(f"📊 Number of commits: {len(activity['commits'])}")
            print(f"➕ Lines added: {activity['total_additions']}")
            print(f"➖ Lines deleted: {activity['total_deletions']}")
            print(f"📁 Active projects: {', '.join(activity['projects'])}")

            # Categories
            if activity['categories']:
                print("🏷️  Activity types:")
                for category, count in sorted(activity['categories'].items(), key=lambda x: x[1], reverse=True):
                    print(f"   • {category.title()}: {count} commits")

            # Top commits
            print("💻 Key commits:")
            sorted_commits = sorted(activity['commits'], key=lambda x: x['time_estimate'], reverse=True)
            for i, commit in enumerate(sorted_commits[:3], 1):
                time_str = f"{commit['time_estimate']}min"
                changes = commit['additions'] + commit['deletions']
                complexity_emoji = {'low': '🟢', 'medium': '🟡', 'high': '🔴'}
                complexity_indicator = complexity_emoji.get(commit['complexity'], '⚪')
                print(f"   {i}. [{commit['project']}] {commit['message']}")
                print(
                    f"      ⏱️ {time_str} | 📝 {changes} changes | {complexity_indicator} {commit['complexity']} | 🏷️ {', '.join(commit['categories'])}")

        # Summary
        print(f"\n{'=' * 80}")
        print("📈 Summary")
        print(f"{'=' * 80}")
        active_days = len([d for d in daily_activities if daily_activities[d]['commits']])
        print(f"🗓️  Active days: {active_days}")
        print(f"⏱️  Total estimated time: {total_time_hours:.1f} hours")
        print(f"📊 Total commits: {total_commits}")
        print(f"📝 Total changes: {total_lines} lines")

        if active_days > 0:
            print(f"📊 Average commits per day: {total_commits / active_days:.1f}")
            print(f"⏱️  Average time per day: {total_time_hours / active_days:.1f} hours")

    def _get_weekday_name(self, date):
        """Get weekday name"""
        weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        return weekdays[date.weekday()]

    def _generate_json_report(self, daily_activities):
        """Generate JSON report"""
        # Convert sets to lists for JSON serialization
        json_data = {}
        for date, activity in daily_activities.items():
            json_data[str(date)] = {
                'commits': activity['commits'],
                'total_additions': activity['total_additions'],
                'total_deletions': activity['total_deletions'],
                'total_time_minutes': activity['total_time_minutes'],
                'categories': dict(activity['categories']),
                'projects': list(activity['projects'])
            }
        return json.dumps(json_data, indent=2, ensure_ascii=False)

    def _generate_markdown_report(self, daily_activities):
        """Generate Markdown report"""
        md = "# GitLab Activity Report\n\n"

        sorted_dates = sorted(daily_activities.keys())

        for date in sorted_dates:
            activity = daily_activities[date]

            if not activity['commits']:
                continue

            hours = activity['total_time_minutes'] / 60

            md += f"## {date} ({self._get_weekday_name(date)})\n\n"
            md += f"- ⏱️ Estimated time: {hours:.1f} hours\n"
            md += f"- 📊 Commits: {len(activity['commits'])}\n"
            md += f"- ➕ Lines added: {activity['total_additions']}\n"
            md += f"- ➖ Lines deleted: {activity['total_deletions']}\n"
            md += f"- 📁 Projects: {', '.join(activity['projects'])}\n\n"

            md += "### Key commits:\n\n"
            sorted_commits = sorted(activity['commits'], key=lambda x: x['time_estimate'], reverse=True)
            for commit in sorted_commits[:5]:
                md += f"- **{commit['project']}**: {commit['message']}\n"
                md += f"  - Time: {commit['time_estimate']}min | Changes: {commit['additions'] + commit['deletions']} | Complexity: {commit['complexity']}\n"

            md += "\n---\n\n"

        return md


def main():
    parser = argparse.ArgumentParser(description='GitLab Activity Analyzer')
    parser.add_argument('--gitlab-url', help='GitLab URL (default: from .env or https://gitlab.com)')
    parser.add_argument('--token', help='Personal Access Token (default: from .env)')
    parser.add_argument('--username', help='GitLab username (default: from .env)')
    parser.add_argument('--start-date', required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', required=True, help='End date (YYYY-MM-DD)')
    parser.add_argument('--output', choices=['console', 'json', 'markdown'], default='console',
                        help='Output format')
    parser.add_argument('--output-file', help='Output file (for json and markdown)')

    args = parser.parse_args()

    try:
        start_date = datetime.strptime(args.start_date, '%Y-%m-%d')
        end_date = datetime.strptime(args.end_date, '%Y-%m-%d')

        if start_date > end_date:
            print("Error: Start date cannot be after end date")
            sys.exit(1)

        analyzer = GitLabAnalyzer(args.gitlab_url, args.token, args.username)
        daily_activities = analyzer.analyze_period(start_date, end_date)

        if args.output == 'console':
            analyzer.generate_report(daily_activities, 'console')
        else:
            report_content = analyzer.generate_report(daily_activities, args.output)

            if args.output_file:
                with open(args.output_file, 'w', encoding='utf-8') as f:
                    f.write(report_content)
                print(f"Report saved to {args.output_file}")
            else:
                print(report_content)

    except ValueError as e:
        print(f"Date format error: {e}")
        print("Correct format: YYYY-MM-DD (e.g., 2024-01-15)")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
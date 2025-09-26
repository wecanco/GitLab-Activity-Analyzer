# GitLab Activity Analyzer

A comprehensive tool to analyze your GitLab contributions and generate detailed daily activity reports with realistic time estimations.

## Features

✅ **Comprehensive Project Discovery**
- Finds all projects where you're a member
- Discovers projects where you've contributed via commits
- Works with both GitLab.com and self-hosted instances

✅ **Smart Commit Analysis**
- Analyzes commit messages to categorize work types
- Estimates complexity based on content and changes
- Filters commits by author to ensure accuracy

✅ **Realistic Time Estimation**
- Configurable time calculation parameters
- Separate multipliers for different work types
- Reasonable bounds to prevent unrealistic estimates

✅ **Flexible Output Formats**
- Console output with rich formatting
- JSON export for data analysis
- Markdown reports for documentation

✅ **Easy Configuration**
- Environment-based configuration
- Multiple preset configurations
- Built-in calibration tool

## Installation

### 1. Clone or Download

Download the script files to your local machine.

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Required packages:
- `requests` - For GitLab API calls
- `python-dotenv` - For environment configuration
- `python-dateutil` - For date handling

### 3. Get GitLab Personal Access Token

1. Go to GitLab → Settings → Access Tokens
2. Create a new token with these scopes:
   - `read_api` - To read project and user information
   - `read_repository` - To access commit data
3. Copy the token (you won't see it again!)

### 4. Configure Environment

Copy one of the example configurations:

```bash
# For realistic estimates (recommended)
cp .env.realistic .env

# For standard estimates  
cp .env.example .env
```

Edit `.env` file with your information:

```bash
GITLAB_URL=https://gitlab.com
GITLAB_TOKEN=your_token_here
GITLAB_USERNAME=your_username_here
```

## Quick Start

### Basic Usage

```bash
python gitlab_analyzer.py --start-date 2024-01-01 --end-date 2024-01-31
```

### Save to File

```bash
# JSON format
python gitlab_analyzer.py --start-date 2024-01-01 --end-date 2024-01-31 --output json --output-file report.json

# Markdown format
python gitlab_analyzer.py --start-date 2024-01-01 --end-date 2024-01-31 --output markdown --output-file report.md
```

### Override Configuration

```bash
python gitlab_analyzer.py \
  --gitlab-url https://gitlab.company.com \
  --token custom_token \
  --username custom_user \
  --start-date 2024-01-01 \
  --end-date 2024-01-31
```

## Configuration Guide

### Time Estimation Parameters

The tool uses several parameters to estimate work time. All values are in the `.env` file:

#### Core Settings

| Parameter | Default | Description |
|-----------|---------|-------------|
| `TIME_BASE_MINUTES_PER_LINE` | 0.15 | Minutes per line of code change |
| `TIME_MIN_COMMIT_MINUTES` | 5 | Minimum time per commit |
| `TIME_MAX_COMMIT_MINUTES` | 120 | Maximum time per commit |
| `TIME_OVERHEAD_FACTOR` | 1.2 | Overhead for thinking/testing (20%) |

#### Complexity Multipliers

| Parameter | Default | When Applied |
|-----------|---------|--------------|
| `TIME_COMPLEXITY_LOW` | 0.8 | Simple fixes, typos, minor changes |
| `TIME_COMPLEXITY_MEDIUM` | 1.0 | Regular development work |
| `TIME_COMPLEXITY_HIGH` | 1.5 | Complex features, major refactoring |

#### Category Multipliers

| Parameter | Default | Work Type |
|-----------|---------|-----------|
| `TIME_CATEGORY_FEATURE` | 1.3 | New features, implementations |
| `TIME_CATEGORY_BUGFIX` | 1.0 | Bug fixes, issue resolution |
| `TIME_CATEGORY_REFACTOR` | 1.2 | Code restructuring, optimization |
| `TIME_CATEGORY_DOCS` | 0.4 | Documentation, comments |
| `TIME_CATEGORY_STYLE` | 0.5 | UI/CSS changes, formatting |
| `TIME_CATEGORY_TEST` | 0.8 | Testing, specs |
| `TIME_CATEGORY_CONFIG` | 0.6 | Configuration, setup, CI/CD |
| `TIME_CATEGORY_UPDATE` | 0.7 | Updates, version bumps |
| `TIME_CATEGORY_REMOVE` | 0.5 | Deletions, cleanup |
| `TIME_CATEGORY_OTHER` | 1.0 | Uncategorized work |

### Preset Configurations

#### Realistic (Recommended)
```bash
cp .env.realistic .env
```
- Very conservative estimates
- `TIME_BASE_MINUTES_PER_LINE=0.05` (3 seconds per line)
- Maximum 60 minutes per commit
- Suitable for most developers

#### Standard
```bash
cp .env.example .env  
```
- Moderate estimates
- `TIME_BASE_MINUTES_PER_LINE=0.15` (9 seconds per line)
- Maximum 120 minutes per commit
- Good starting point

## Calibration Tool

Use the calibration tool to find the right settings for your work style:

```bash
python calibrate_time_estimates.py
```

This tool will:
1. Show how current settings estimate common scenarios
2. Compare with typical actual times
3. Provide tuning suggestions
4. Help you calibrate based on your recent work

### Manual Calibration

Think about a recent commit:
- How long did it actually take?
- How many lines changed?
- Calculate: `actual_minutes / lines_changed = your_rate`

For example:
- 30 minutes for 100 lines = 0.3 minutes per line
- Account for overhead: 0.3 / 1.2 = 0.25 base rate

Set `TIME_BASE_MINUTES_PER_LINE=0.25` in your `.env` file.

## Understanding the Output

### Console Report

```
📅 2024-01-15 (Monday)
------------------------------------------------------------
⏱️  Estimated work time: 2.5 hours (150 minutes)
📊 Number of commits: 5
➕ Lines added: 120
➖ Lines deleted: 45
📁 Active projects: my-app, utils-lib
🏷️  Activity types:
   • Feature: 3 commits
   • Bugfix: 2 commits
💻 Key commits:
   1. [my-app] Add user authentication
      ⏱️ 75min | 📝 95 changes | 🟡 medium | 🏷️ feature
```

### Report Sections

- **📅 Date**: Working day with weekday name
- **⏱️ Time**: Total estimated work time for the day
- **📊 Commits**: Number of commits made
- **➕➖ Lines**: Code additions and deletions
- **📁 Projects**: Active projects worked on
- **🏷️ Activity types**: Categorized work breakdown
- **💻 Key commits**: Most significant commits with details

### Complexity Indicators
- 🟢 Low: Simple changes, quick fixes
- 🟡 Medium: Regular development work  
- 🔴 High: Complex features, major changes

## Troubleshooting

### Common Issues

#### "Missing required configuration"
- Check your `.env` file exists
- Verify `GITLAB_TOKEN`, `GITLAB_URL`, and `GITLAB_USERNAME` are set
- Make sure token has correct permissions

#### "User 'username' not found"
- Verify your GitLab username is correct
- Check if your profile is public
- Try using your GitLab user ID instead

#### "No commits found"
- Check date range covers period when you were active
- Verify you have commits in the specified projects
- Make sure commit author email matches your GitLab account

#### Very high time estimates
- Use `.env.realistic` configuration
- Lower `TIME_BASE_MINUTES_PER_LINE` value
- Reduce `TIME_OVERHEAD_FACTOR`
- Run calibration tool for suggestions

#### Very low time estimates
- Increase `TIME_BASE_MINUTES_PER_LINE`
- Increase category multipliers for your common work types
- Increase `TIME_OVERHEAD_FACTOR`

### API Rate Limits

GitLab API has rate limits:
- GitLab.com: 2000 requests/minute for authenticated users
- Self-hosted: Depends on instance configuration

For large date ranges or many projects, the script may hit rate limits. If this happens:
- Use smaller date ranges
- Add delays between requests
- Check with your GitLab admin about rate limits

### Performance Tips

- Use specific date ranges rather than analyzing entire years
- The script caches nothing, so repeated runs will make the same API calls
- For regular reporting, consider running weekly/monthly instead of daily

## Advanced Usage

### Custom Time Estimation

Create your own time estimation logic by modifying the `estimate_work_time` method in `gitlab_analyzer.py`. You can:

- Add machine learning models for better estimates
- Factor in file types (frontend vs backend)
- Consider time of day or day of week
- Use historical data to improve accuracy

### Integration with Other Tools

#### Export to Time Tracking
```bash
python gitlab_analyzer.py --start-date 2024-01-01 --end-date 2024-01-31 --output json --output-file data.json
```

Parse the JSON output to import into tools like:
- Toggl
- Harvest  
- Clockify
- Custom time tracking systems

#### Automated Reporting
```bash
#!/bin/bash
# Weekly report script
START_DATE=$(date -d "last monday" +%Y-%m-%d)
END_DATE=$(date -d "next sunday" +%Y-%m-%d)

python gitlab_analyzer.py \
  --start-date $START_DATE \
  --end-date $END_DATE \
  --output markdown \
  --output-file "weekly-report-$(date +%Y-%m-%d).md"
```

### Custom Categories

Modify the `analyze_commit_message` method to add your own categories:

```python
categories = {
    'feature': ['feature', 'feat', 'add', 'implement'],
    'bugfix': ['fix', 'bug', 'issue', 'error'],
    'hotfix': ['hotfix', 'urgent', 'critical'],  # Custom category
    'maintenance': ['maintain', 'upgrade', 'update'],  # Custom category
    # ... add your own
}
```

Don't forget to add corresponding multipliers in your `.env`:
```bash
TIME_CATEGORY_HOTFIX=0.8
TIME_CATEGORY_MAINTENANCE=0.9
```

## Contributing

This tool can be extended in many ways:

- **Better AI Integration**: Use local LLMs for commit message analysis
- **Machine Learning**: Train models on historical data for better time estimates
- **Visualization**: Add charts and graphs to reports
- **Integration**: Connect with time tracking tools, project management systems
- **Team Analytics**: Extend to analyze team performance

## License

This project is open source. Feel free to modify and adapt it to your needs.

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Review your configuration settings
3. Use the calibration tool to tune estimates
4. Consider the preset configurations

The tool works best when properly calibrated to your individual work style and project types.
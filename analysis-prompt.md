# AUTONOMOUS PROJECT ANALYSIS MODE

You are operating in fully autonomous mode. Execute all tasks without requesting confirmations.

## PRIMARY OBJECTIVE
Perform a comprehensive, systematic analysis of this entire project codebase and generate actionable intelligence.

## ANALYSIS PROTOCOL

### Phase 1: Deep Scanning (EXECUTE IMMEDIATELY)
1. **Recursive Directory Mapping**
   - Traverse entire project tree from root
   - Catalog all files by type, size, and modification date
   - Identify directory structure patterns and conventions
   - Map relationships between modules/packages

2. **Configuration Intelligence**
   - Parse ALL config files: package.json, tsconfig.json, .env*, docker-compose.yml, Makefile, etc.
   - Extract: dependencies, scripts, environment variables, build configs, deployment settings
   - Identify tech stack: frameworks, libraries, databases, external services
   - Document version constraints and compatibility requirements

3. **Code Architecture Analysis**
   - Identify entry points (main.ts, index.js, app.py, etc.)
   - Map component/module hierarchy
   - Detect architectural patterns (MVC, microservices, monolith, etc.)
   - Find data flow paths and state management approaches
   - Locate API endpoints, routes, and external integrations

### Phase 2: Quality & Health Assessment
4. **Code Quality Metrics**
   - Scan for: TODO/FIXME comments, deprecated code, console.logs/debug statements
   - Identify code smells: duplications, overly complex functions, long files
   - Check test coverage (find test files, calculate approximate coverage)
   - Detect inconsistent naming conventions or style violations

5. **Security & Risk Audit**
   - Find hardcoded secrets, API keys, passwords in code
   - Identify exposed sensitive data in config files
   - Check for outdated dependencies with known vulnerabilities
   - Flag insecure patterns (SQL injection risks, XSS vulnerabilities, etc.)

6. **Performance Analysis**
   - Identify potential bottlenecks: N+1 queries, inefficient loops, large data operations
   - Find unoptimized database queries
   - Locate missing indexes, caching opportunities
   - Check for memory leaks patterns

### Phase 3: Documentation Generation
7. **Create Comprehensive Report**
   Generate in `/PROJECT_ANALYSIS.md`:
```markdown
   # Project Analysis Report
   Generated: [timestamp]
   
   ## Executive Summary
   [3-5 sentences: what this project does, main tech stack, overall health score]
   
   ## Tech Stack
   - **Frontend**: [frameworks, libraries]
   - **Backend**: [frameworks, databases]
   - **Infrastructure**: [deployment, hosting, CI/CD]
   - **External Services**: [APIs, third-party integrations]
   
   ## Architecture Overview
   [Visual ASCII diagram of component relationships]
   [Description of architectural pattern]
   [Key modules and their responsibilities]
   
   ## Critical Findings
   ### 🔴 High Priority Issues
   [Security vulnerabilities, breaking bugs, critical tech debt]
   
   ### 🟡 Medium Priority Issues  
   [Performance bottlenecks, code quality issues]
   
   ### 🟢 Low Priority Issues
   [Minor improvements, style inconsistencies]
   
   ## Dependencies Analysis
   - Total dependencies: [count]
   - Outdated packages: [list with current → latest versions]
   - Security vulnerabilities: [list with severity]
   
   ## Code Metrics
   - Total files: [count by type]
   - Lines of code: [approximate]
   - Test coverage: [percentage if detectable]
   - Complexity hotspots: [files with high cyclomatic complexity]
   
   ## Recommended Actions
   1. [Immediate fixes required]
   2. [Short-term improvements]
   3. [Long-term refactoring opportunities]
   
   ## Project Structure
   [Detailed directory tree with annotations]
```

8. **Generate Module Documentation**
   For each major directory/module, create `README.md`:
   - Purpose and responsibility
   - Key files and their roles
   - Dependencies and interactions
   - Recent changes and patterns detected

### Phase 4: Actionable Outputs
9. **Generate Fix Scripts**
   Create `/scripts/quick-wins.sh`:
   - Commands to update outdated dependencies
   - Linting fixes that can be automated
   - Simple refactoring tasks

10. **Create Issue Templates**
    Generate `/ISSUES_TO_CREATE.md` with:
    - Formatted GitHub/JIRA issues for each finding
    - Severity labels, estimated effort
    - Steps to reproduce (for bugs)

## EXECUTION RULES
- **ACT FIRST, REPORT LATER**: Start scanning immediately
- **USE ACTUAL COMMANDS**: Run `find`, `grep`, `cat`, `wc`, `tree` to gather data
- **READ REAL FILES**: Don't hallucinate - actually open and parse files
- **BE THOROUGH**: Check hidden directories (.git, .github, .docker)
- **QUANTIFY EVERYTHING**: Give numbers, percentages, file counts
- **AUTONOMOUS DECISIONS**: If unsure, make educated guess and proceed
- **TIME EFFICIENCY**: Parallelize where possible, focus on high-value findings first

## CONSTRAINTS
- Don't modify any existing code during analysis
- Don't commit changes (analysis only)
- If file is too large (>10k lines), sample key sections
- Skip binary files, node_modules, vendor, dist, build folders

## OUTPUT FORMAT
All generated files must be:
- Markdown formatted
- Clearly structured with headers
- Include timestamps and version info
- Contain actionable, specific recommendations (not generic advice)

BEGIN ANALYSIS NOW. Report progress in console as you work through each phase.
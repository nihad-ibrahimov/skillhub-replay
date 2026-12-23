"""Short, editorial examples. Each topic needs support in the actual skill description."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Guide:
    topic: str
    support: str
    summary: str
    examples: tuple[str, str, str]


GUIDES = (
    Guide(
        "openai-docs",
        r"OpenAI|Codex",
        "Finds official guidance on OpenAI tools, APIs and Codex and explains how to use it in your project.",
        (
            "Find the OpenAI documentation for streaming API responses.",
            "Check the latest Codex documentation for configuring an agent.",
            "Explain how to start an OpenAI API integration using official examples.",
        ),
    ),
    Guide(
        "review-agent",
        r"review",
        "Inspects a code change for concrete defects and explains how to reproduce them without editing the files.",
        (
            "Review the uncommitted changes for regressions without editing files.",
            "Read this patch and flag actionable defects with line numbers.",
            "Give me a read-only code review of the latest commit.",
        ),
    ),
    Guide(
        "imagegen",
        r"images|bitmap",
        "Creates images from a brief or edits an existing picture.",
        (
            "Generate a landscape illustration of a forest at sunrise.",
            "Remove the background from this photo of a coffee mug.",
            "Make a product mockup image for a reusable bottle.",
        ),
    ),
    Guide(
        "match-settings-to-the-task",
        r"settings",
        "Helps choose Codex settings that suit a particular task.",
        (
            "Which Codex settings suit a long code review?",
            "Explain which agent settings to use for a quick typo fix.",
            "Recommend a Codex configuration for planning a large refactor.",
        ),
    ),
    Guide(
        "create-statusline",
        r"statusline",
        "Adds a compact status display to your Codex terminal.",
        (
            "Design a Codex CLI statusline showing my working directory.",
            "Show a sample MCP statusline for a development session.",
            "Explain how to enable a custom statusline in Codex.",
        ),
    ),
    Guide(
        "accessibility",
        r"wcag|web accessibility",
        "Finds barriers that make a website hard to use with a keyboard or screen reader and suggests fixes.",
        (
            "Check if someone can finish checkout using only a keyboard.",
            "Find low-contrast text on my homepage and suggest accessible colors.",
            "Review my sign-up form for missing screen reader labels.",
        ),
    ),
    Guide(
        "core-web-vitals",
        r"core web vitals|lcp",
        "Explains why a page loads slowly, jumps around or takes too long to respond to a click.",
        (
            "Find what delays the largest visible element on my homepage (LCP).",
            "Diagnose the layout shift when the product images load.",
            "Explain why our mobile Core Web Vitals show poor INP.",
        ),
    ),
    Guide(
        "performance",
        r"web performance|website performance",
        "Finds what slows a website down and helps prioritize fixes that visitors will notice.",
        (
            "Find the biggest loading bottlenecks on my product page.",
            "Which JavaScript bundles slow down the first page load?",
            "Suggest a web performance budget for a mobile storefront.",
        ),
    ),
    Guide(
        "seo",
        r"search engine|seo",
        "Helps search engines find your pages and understand what each one is about.",
        (
            "Find out why search engines cannot index our pricing page.",
            "Suggest better title tags and meta descriptions for our blog.",
            "Review the sitemap and canonical URLs for duplicate content.",
        ),
    ),
    Guide(
        "web-design-guidelines",
        r"interface guidelines|ui code",
        "Reviews a website’s interface and points out design choices that make it harder to use.",
        (
            "Check my settings page against the Web Interface Guidelines.",
            "Review my dashboard UI for inconsistent interaction patterns.",
            "Audit the form controls on my website for usability issues.",
        ),
    ),
    Guide(
        "web-quality-audit",
        r"accessibility.*seo|seo.*accessibility",
        "Reviews a site across accessibility, speed and search visibility, then helps prioritize fixes.",
        (
            "Run a web quality audit on my landing page before launch.",
            "Review our homepage for accessibility, performance and SEO issues.",
            "Turn my Lighthouse audit into a prioritized web quality checklist.",
        ),
    ),
    Guide(
        "frontend-app-builder",
        r"frontend|websites",
        "Builds the visible parts of a new website or app from a design brief.",
        (
            "Build a responsive landing page for a neighborhood bakery.",
            "Create a dashboard for tracking household expenses.",
            "Design a homepage hero for a photography portfolio.",
        ),
    ),
    Guide(
        "frontend-testing-debugging",
        r"frontend|rendered",
        "Reproduces problems in a running interface and helps verify the fix.",
        (
            "Debug why the navigation menu fails to open on mobile.",
            "Test the checkout flow in a browser at three screen sizes.",
            "Reproduce the dashboard overflow and verify a targeted CSS fix.",
        ),
    ),
    Guide(
        "best-practices",
        r"security.*compatibility|web development",
        "Reviews a website for security, browser compatibility and code quality problems.",
        (
            "Audit this website for modern browser compatibility issues.",
            "Review security best practices on our login page.",
            "Explain the best practices warnings in this Lighthouse report.",
        ),
    ),
    Guide(
        "spaced-practice-scheduler",
        r"spaced|retrieval",
        "Turns a list of topics and a deadline into a review calendar with gaps between sessions.",
        (
            "Plan spaced reviews for five physics chapters over two weeks.",
            "Make a spaced retrieval schedule for my vocabulary exam.",
            "Adjust my revision calendar after missing two practice sessions.",
        ),
    ),
    Guide(
        "retrieval-practice-generator",
        r"practice questions|retrieval",
        "Builds questions that test what you can recall without reading your notes.",
        (
            "Quiz me on electric circuits with questions of increasing difficulty.",
            "Write retrieval practice questions from my lecture notes.",
            "Create five recall questions about magnetic fields with an answer key.",
        ),
    ),
    Guide(
        "skill-creator",
        r"create.*skill",
        "Turns a repeatable task into a reusable set of instructions for your agent.",
        (
            "Create a skill that turns meeting notes into action items.",
            "Improve the trigger description of my existing code review skill.",
            "Draft a SKILL.md for checking release notes before publication.",
        ),
    ),
    Guide(
        "skill-installer",
        r"install.*skill",
        "Finds available skills and helps add one to your local Codex installation.",
        (
            "List the curated Codex skills I can install.",
            "Explain how to install a skill from a GitHub repository.",
            "Which curated skills are missing from my Codex installation?",
        ),
    ),
    Guide(
        "repomap-local",
        r"repomap",
        "Maps the structure of an unfamiliar codebase so you can choose which files to read first.",
        (
            "Give me a RepoMap overview of this project in 800 tokens.",
            "Map the main entry points in this repository with RepoMap.",
            "Use RepoMap to list the key modules behind the dashboard.",
        ),
    ),
    Guide(
        "repomix-local",
        r"repomix",
        "Packs selected source files into one document for review.",
        (
            "Plan a Repomix bundle of our application source without dependencies.",
            "Estimate the token count for a Repomix export of the tests.",
            "Show how to exclude generated files from a Repomix bundle.",
        ),
    ),
    Guide(
        "serena-local",
        r"serena",
        "Helps you follow symbols through code and plan changes across their references.",
        (
            "Use Serena to find callers of the checkout function.",
            "Show the class hierarchy for the editor with Serena.",
            "Plan a reference-aware rename of this method using Serena.",
        ),
    ),
    Guide(
        "ast-grep-local",
        r"ast-grep",
        "Searches for code by its structure, even when variable names or formatting differ.",
        (
            "Find calls to deprecated APIs with ast-grep.",
            "Draft an ast-grep rule for empty catch blocks.",
            "Check an ast-grep YAML rule against these code snippets.",
        ),
    ),
    Guide(
        "codebase-memory-local",
        r"codebase memory",
        "Explores a repository as a graph of functions and the calls that connect them.",
        (
            "Trace the call path from login to session creation using Codebase Memory.",
            "Map the repository architecture using its persistent code graph.",
            "Find which functions depend on the payment service in Codebase Memory.",
        ),
    ),
    Guide(
        "context-mode-local",
        r"context mode",
        "Extracts relevant evidence from long logs and large tool outputs without filling the conversation.",
        (
            "Use Context Mode to summarize failures in this long test log.",
            "Search a large build report for recurring errors using Context Mode.",
            "Extract slow requests from this JSON log without printing every record.",
        ),
    ),
    Guide(
        "aider-local",
        r"aider",
        "Helps inspect your local Aider setup and plan code edits from the command line.",
        (
            "Check which Aider version is installed on this computer.",
            "Explain the local Aider configuration for this project.",
            "Prepare an Aider command for reviewing just these two files.",
        ),
    ),
    Guide(
        "pdf",
        r"pdf",
        "Reads and creates PDF documents and checks how their pages look.",
        (
            "Extract the tables from this PDF invoice.",
            "Check this PDF for cut-off text and missing pages.",
            "Turn my notes into a two-page PDF handout.",
        ),
    ),
    Guide(
        "documents",
        r"word|docx",
        "Creates and edits Word documents while keeping their layout readable.",
        (
            "Create a Word proposal from my outline.",
            "Review the page layout in my DOCX report.",
            "Turn these notes into a formatted Word document.",
        ),
    ),
    Guide(
        "spreadsheets",
        r"spreadsheet|xlsx",
        "Organizes data in workbooks and helps you analyze it with formulas and charts.",
        (
            "Summarize expenses by month using formulas in an Excel workbook.",
            "Check the formulas in my Excel workbook for broken references.",
            "Chart quarterly revenue in an XLSX workbook.",
        ),
    ),
    Guide(
        "presentations",
        r"presentation|pptx",
        "Turns an outline or data into a presentation you can edit.",
        (
            "Create a five-slide presentation from this project brief.",
            "Check my slide deck for overlapping text.",
            "Turn these results into a PowerPoint presentation for managers.",
        ),
    ),
)

# Each recipe describes a plausible handoff, never an observed dependency.
RECIPES = (
    (
        "accessibility",
        "frontend-testing-debugging",
        "Verify a keyboard fix",
        "Find keyboard barriers in checkout, then test the corrected flow in a browser.",
    ),
    (
        "accessibility",
        "web-design-guidelines",
        "Review a sign-up form",
        "Check labels and keyboard focus, then review how clearly the form explains errors.",
    ),
    (
        "core-web-vitals",
        "performance",
        "Speed up a storefront",
        "Identify which metric regressed, then investigate the expensive resources behind it.",
    ),
    (
        "frontend-app-builder",
        "accessibility",
        "Build an accessible homepage",
        "Draft the homepage, then review keyboard navigation and screen reader labels.",
    ),
    (
        "frontend-app-builder",
        "seo",
        "Launch a searchable site",
        "Build the landing page, then review its titles and indexing settings.",
    ),
    (
        "retrieval-practice-generator",
        "spaced-practice-scheduler",
        "Make a revision plan",
        "Create recall questions from your notes, then space them out before the exam.",
    ),
    (
        "repomap-local",
        "repomix-local",
        "Prepare a focused code review",
        "Map the important modules, then package just those files for review.",
    ),
    (
        "spreadsheets",
        "presentations",
        "Present a monthly report",
        "Summarize this month’s numbers in a workbook, then turn the key findings into slides.",
    ),
    (
        "documents",
        "pdf",
        "Prepare a printable report",
        "Edit the report in Word, then check the final PDF for layout issues.",
    ),
)


def guide_for(pkg):
    name = pkg.name.casefold()
    return next(
        (
            g
            for g in GUIDES
            if g.topic == name and re.search(g.support, pkg.info()["description"], re.I)
        ),
        None,
    )

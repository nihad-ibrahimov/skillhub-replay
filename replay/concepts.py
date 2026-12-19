"""English search vocabulary. Expand concepts only when the catalog uses them."""

import re

# Match whole words in punctuation-normalized text. Prefer compound cues to
# inferring intent from an isolated term like "review", "call" or "rate".
VOCABULARY = {
    # Product, sales and business terminology
    "a11y accessibility audit": r"wcag|accessibility guidelines|keyboard (?:use|navigation)|with a keyboard",
    "ab test": r"a b test|split test|controlled experiment|compare.{0,24}variations",
    "board deck": r"(?:directors?|board).{0,24}(?:slides|presentation)|(?:slides|presentation).{0,28}(?:directors?|board)",
    "churn retention": r"(?:subscribers?|customers?).{0,28}(?:leav\w+|cancel\w+|stay on)|customer retention",
    "codebase onboarding": r"(?:new hire|new engineer|join\w*).{0,36}(?:repo\w*|codebase)|repo\w*.{0,24}new engineer",
    "cold email": r"cold outreach|outbound (?:note|mail|message)|introduce myself to a lead",
    "pricing": r"how much.{0,24}charge|price points?",
    "referral": r"invite friends|refer a friend|bringing in new customers",
    "rfp": r"requests? for proposals?|tender response|bid submission",
    "schema markup": r"structured data.{0,30}pages?|rich (?:snippets|results)|json ld",
    "paywall upgrade": r"(?:free|trial) users?.{0,26}(?:paid|upgrade)|upgrade prompt",
    "vendor": r"suppliers|external providers?",
    "user story": r"user stories|as a user|backlog story|story acceptance criteria",
    "daily production": r"units.{0,20}(?:produce|make)|manufacturing output",
    "office hours": r"drop in session|weekly.{0,15}q a",
    "hackathon": r"hack day|coding competition",
    "briefing": r"prep notes",
    "brand": r"editorial guidelines|brand voice",
    # Engineering and release operations
    "dependency audit": r"package health|libraries.{0,24}(?:outdated|unmaintained)",
    "feature flags": r"(?:feature|rollout) toggles?|feature switch\w*|turn.{0,14}features on",
    "git worktree": r"parallel (?:git )?checkouts?|branches at once",
    "mcp": r"model context protocol",
    "hook": r"before.{0,22}calls? a tool|after (?:each|every) (?:file )?edit",
    "frontend design": r"(?:web interface|landing page).{0,24}(?:look|design)|(?:attractive|polished).{0,28}web interface",
    "output schema": r"(?:shape|fields).{0,30}(?:results|returns)|(?:output|result) fields",
    "find skills": r"(?:ready made|locate|discover|find|look for).{0,24}skills?",
    "package manager": r"(?:pip|npm|yarn|pnpm) to (?:uv|poetry|yarn|npm|pnpm)",
    "chat": r"chat channel",
    "logs loki": r"log labels?",
    "architecture decision records": r"adr[s]?|architectur\w* (?:decision|tradeoff)s?",
    "changelog release notes": r"release notes|change (?:summary|log)|version history",
    "data quality validation": r"(?:invalid|bad|malformed|dirty) (?:records|rows|datasets?|data)|data (?:quality|validity)",
    "data storytelling": r"(?:metrics|results|data|charts?).{0,36}(?:story|narrative)|(?:message|story).{0,24}chart",
    "distributed tracing": r"(?:requests?|latency|time|trace).{0,40}(?:between|across|through) (?:multiple )?(?:micro)?services",
    "gdpr privacy": r"right to (?:erasure|be forgotten)|eu (?:data protection|privacy)",
    "runbook incident": r"(?:recovery|outage) (?:procedure|guide|steps)|(?:steps|procedures?).{0,35}(?:on call|responders)|(?:incident|outage) playbook",
    "postmortem": r"(?:outage|incident) (?:timeline|retrospective|review)|(?:after|following) (?:an? |the )?(?:incident|outage)",
    "openapi specification": r"swagger|api contract|machine readable api",
    "python packaging": r"(?:pip install|distribute|publish).{0,28}(?:module|library|package|wheel)",
    "screen reader accessibility": r"voiceover|nvda|jaws screen|blind users",
    "sql optimization": r"(?:full )?table scan|(?:slow|expensive) (?:sql|join|quer\w+)|join.{0,22}index",
    "state management": r"(?:synchroniz\w+|share\w*).{0,35}(?:components|react state)",
    "context engineering": r"(?:losing|loses|lost|budget|running out of) context|(?:wast\w+|sav\w+) tokens",
    "incremental": r"(?:step|slice|chunk) at a time|small increments",
    "idea refinement": r"flesh out|vague (?:idea|concept)|rough (?:idea|concept)",
    "shipping launch": r"ready to ship|rollout plan|go live checklist",
    "debugging": r"(?:broken|faulty|failing) (?:node|step)|what went wrong",
    "error handling": r"retry|notify.{0,30}fails|handle failures?",
    "binary data": r"attachments?|image bytes|(?:send|pass|receive).{0,25}(?:pdf|bytes|binary)",
    "credentials security": r"(?:hide|keep|remove|protect).{0,18}(?:secrets?|tokens?|credentials?)",
    "code search": r"(?:find|locate|where).{0,35}(?:class|function|method|source file)",
    # Infrastructure, deployment and monitoring
    "opentelemetry": r"otel",
    "performance latency": r"latency (?:rca|issue|regression)|(?:endpoint|api|response).{0,18}(?:slow|lag)",
    "oncall": r"on call|paged|pager|(?:escalation|responder) shifts?",
    "cardinality": r"(?:labels?|series).{0,24}(?:explos\w+|explod\w+|too many)|high cardinality",
    "synthetic monitoring checks": r"availability (?:probe|test|check)|uptime check|ping.{0,25}(?:url|endpoint|website)",
    "label strategy": r"dimensions.{0,32}metrics|metric dimensions",
    "promql": r"requests per second.{0,35}prometheus|prometheus quer\w+",
    "datasources provisioning": r"data ?source (?:setup|provision\w*|config\w*)|backend connection",
    "load performance test": r"spike in (?:visitors|traffic)|load test(?:ing)?",
    "docs documentation": r"manual for|reference guide|supported (?:\w+ )?options",
    "config configuration": r"toml|configuration file",
    "database": r"relational (?:records?|data|storage)|sql storage",
    "deploy deployment": r"publish.{0,26}(?:site|app)|get.{0,16}live on|take.{0,16}live",
    "forms": r"contact form|form (?:entries|submissions?)",
    "functions": r"(?:node|serverless|lambda) handler",
    # Speech, media and workplace tools
    "music": r"backing track|instrumental|soundtrack|piano",
    "sound effects": r"(?:thunder|door|footsteps?|ambient) (?:sound|noise)|audio effects?",
    "search": r"look.{0,16}up online|look up.{0,20}online|web results|web search",
    "monitor": r"watch the web|alert me when|notify me (?:of|when)",
    "decision trace": r"who decided|why (?:was|did).{0,40}(?:decid\w*|choose)|discussion behind",
    "dependency map": r"depend on (?:each|one) another|depend on each other|teams?.{0,18}blocking",
    "company knowledge search": r"internal (?:page|policy|guide)|onboarding guide",
    "spec backlog": r"prd|product requirements document",
    "standup": r"scrum update|daily scrum|(?:team|standup).{0,16}this morning",
    "meeting sdk": r"embed.{0,24}meetings?|meeting client",
    "weekly wrap": r"(?:week|weekly) recap|(?:deals?|sales|pipeline).{0,18}this week|friday s wins",
    "hiring screener": r"screen.{0,16}(?:applicants?|candidates?)|resumes",
    "email sequence": r"(?:emails?|messages).{0,28}(?:after signup|over .{0,10}weeks|onboarding)|drip campaign",
    "performance review": r"annual appraisal|employee feedback|performance appraisal|summarize.{0,16}work this year",
    "stakeholder update": r"(?:communicate|tell|notify).{0,32}(?:sponsors|leadership|stakeholders)",
    "user research": r"qualitative study|usability study|customer interviews",
    "ux copy": r"button (?:text|label)|microcopy|empty state",
    "nda": r"confidentiality agreement|non disclosure",
    "triage": r"(?:classify|assign|prioritize).{0,32}(?:severity|risk)",
    "pipeline": r"open opportunities|across the funnel",
    "objection": r"prospect.{0,16}(?:concerns?|hesitat\w+)|sales objections?",
    "win loss": r"(?:prospect|buyer|customer).{0,26}(?:competitor|choose another)",
    "messaging": r"(?:post|send).{0,24}(?:channel|chat)|channel message",
    "inventory": r"restock|reorder|stock shortages",
    "reputation": r"public (?:complaints|reviews)|online reviews",
    "sprint planning": r"(?:weeks?|sprint).{0,20}(?:tickets|backlog)|story points",
    "daily briefing": r"morning briefing",
    "architecture decision": r"choosing (?:an? |this )?architecture|architecture tradeoffs?",
    "research": r"(?:web|online|in depth) research|cited report",
    "frontend session": r"browser (?:failure|session|crash)",
    "seo audit": r"technical (?:search|seo)|search visibility|invisible in search",
    "job post builder": r"(?:write|draft|publish).{0,20}(?:vacancy|job listing)",
    "data tables": r"(?:save|persist).{0,20}(?:rows|records).{0,16}between",
    "sdk": r"use.{0,25}in my (?:node|python|java|ruby) app",
    "api key": r"(?:set up|configure).{0,20}credentials|credentials working",
    "catch up": r"daily digest",
    "graph": r"people and projects|connected (?:people|projects)",
    "kpi dashboard": r"(?:view|track|monitor).{0,28}business performance",
    "investigate cloud test": r"(?:failed|failing).{0,18}(?:hosted|cloud).{0,20}(?:test|run)",
    "expressions": r"(?:field|parameter).{0,22}previous (?:node|step)",
    "monitoring": r"alert me when|keep an eye on",
    # Finance and reporting
    "variance": r"(?:miss|over|under|against|off).{0,16}budget|budget (?:gap|deviation)",
    "billing": r"monthly (?:fees|spending)|failed renewals?|recurring charges",
    "market sizing": r"how big.{0,30}market|market opportunity",
    "equity research": r"public (?:company|companies)|listed compan\w+",
    "recon reconciliation": r"tie.{0,18}balances|reconcile accounts",
    "parse doc": r"(?:read|process).{0,22}paperwork",
    "pitch deck": r"presentation.{0,24}(?:prospective|potential) (?:banking )?client",
    "model update": r"(?:roll|incorporate).{0,36}(?:figures|results).{0,24}forecast",
    "catalyst": r"(?:move|affect|impact) (?:this |the )?stock",
    "unit economics": r"per unit (?:costs?|margins?)|unit margins?",
    "earnings analysis": r"results.{0,28}expectations|after.{0,16}earnings|earnings surprise",
    "lbo": r"buyout model|leveraged buyout",
    "dd diligence": r"due diligence|during diligence|documents.{0,32}seller",
    "deal screening": r"screen.{0,20}investment|worth a deeper look",
    "deal sourcing": r"(?:build|fill).{0,15}prospect pipeline",
    "initiating coverage": r"first (?:research )?(?:note|report).{0,24}(?:ticker|stock|company)",
    "macro rates": r"rates? markets?|overnight rates",
    "morning note": r"daily market (?:briefing|summary)",
    "pptx slides": r"powerpoint|editable slides",
    "xlsx": r"editable spreadsheet|excel workbook",
    "template": r"reusable.{0,22}(?:style|format)",
    "sector overview": r"industry structure|industry overview",
    "returns analysis": r"(?:investment|portfolio) performance",
}
RULES = [
    (re.compile(r"\b(?:" + pattern + r")\b"), phrase.split())
    for phrase, pattern in VOCABULARY.items()
]


def concepts(query, vocabulary):
    return {
        w for pattern, words in RULES if pattern.search(query) for w in words if w in vocabulary
    }


def speech_direction(query):
    if re.search(
        r"\b(?:transcrib(?:e|es|ed|ing)|transcription|speech to text|audio to text|stt)\b",
        query,
    ):
        return "speech to text"
    if re.search(
        r"\b(?:narrat(?:e|ing|ion|ed)|read.{0,30}aloud|text to speech|tts|spoken recording|voiceover from text)\b",
        query,
    ):
        return "text to speech"
    return None

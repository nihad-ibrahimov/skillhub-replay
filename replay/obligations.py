"""Compare implicit obligations and mutually exclusive output preferences.

These are candidate generators. The caller applies environment and condition checks
before comparison. Implicit conflicts need support from both NLI directions.
"""

import re

LANGUAGES = frozenset(
    """
afrikaans albanian amharic arabic armenian azerbaijani basque bengali bosnian bulgarian
catalan chinese croatian czech danish dutch english estonian farsi filipino finnish french
georgian german greek gujarati hebrew hindi hungarian icelandic indonesian irish italian
japanese kannada kazakh korean kurdish latvian lithuanian malay malayalam mandarin marathi
nepali norwegian persian polish portuguese punjabi romanian russian serbian slovak slovenian
spanish swahili swedish tamil telugu thai turkish ukrainian urdu uzbek vietnamese welsh
""".split()
)
ARTIFACT = re.compile(
    r"(?P<object>.+?) (?:is|are|will be|must be) "
    r"(?P<value>mandatory|compulsory|required|essential|necessary|prohibited|forbidden|banned|not allowed)"
)
NOT_ARTIFACT = re.compile(
    r"\b(?:optional|unless|whether|not|no|or|and|may|can|could|might|should|example|if)\b"
)
DELIVER = {
    "create",
    "generate",
    "provide",
    "include",
    "produce",
    "prepare",
    "supply",
    "submit",
    "add",
    "attach",
    "deliver",
    "write",
    "make",
    "save",
    "require",
    "exist",
}
RESPONSE = re.compile(
    r"(?:respond|reply|answer)(?: to (.+?))? (?:only )?in (?:only )?([a-z]+)(?: only)?$"
)
OUTPUT = re.compile(
    r"(?:send|write|compose|draft|produce|generate|return|display|provide|deliver|print|publish|translate|output|render|format) (.+?) (?:only )?(?:in|into) (?:only )?([a-z]+)(?: only)?$"
)
PASSIVE = re.compile(
    r"(.+?) (?:must|shall|should) be (?:sent |written |generated |returned |printed |displayed |provided |published )?(?:only )?in ([a-z]+)(?: only)?$"
)
LANGUAGE = re.compile(r"(?:the )?(.+?) language (?:must|shall|should) be ([a-z]+)")
USE = re.compile(r"use (?:only )?([a-z]+) for (.+)")
START = re.compile(r"^(?:you )?(?:(?:must|shall|should|always|only) )*")
TOPIC_ALIAS = {
    "replies": "reply",
    "answers": "reply",
    "answer": "reply",
    "responses": "reply",
    "response": "reply",
    "messages": "message",
}
REQUEST = re.compile(
    r"(?:the |our )?(?:customer|client|user|recipient|team|reviewer)s? (?:expects?|requests?|requires?) (.+?) (?:to be )?in ([a-z]+)$"
)
REQUIRES = re.compile(
    r"(?:(?:each|every|the|a|an|all|our|your|this) )?([a-z][\w-]*(?: [a-z][\w-]*){0,3}) "
    r"(?:needs?|requires?|must include|must contain|must have) (?!to |no |not |either )(.+)"
)
OUTPUT_SETTING = re.compile(
    r"(?:the )?(?:default |required )?language for (.+?) (?:is|must be|shall be) ([a-z]+)"
)
SPECIFIC = {"presence", "language"}


def special(claim):
    """Return action, subject, prohibition and value. Preserve the original text as evidence."""
    if m := ARTIFACT.fullmatch(claim):
        subject = m["object"]
        if not NOT_ARTIFACT.search(subject) and len(subject.split()) <= 10:
            neg = m["value"] in {"prohibited", "forbidden", "banned", "not allowed"}
            return "presence", subject, neg, ""
    if m := OUTPUT_SETTING.fullmatch(claim):
        if m[2] in LANGUAGES:
            return (
                "language",
                " ".join(TOPIC_ALIAS.get(w, w) for w in m[1].split()),
                False,
                m[2],
            )
    if m := REQUIRES.fullmatch(claim):
        if (
            not NOT_ARTIFACT.search(claim)
            and not claim.endswith((" required", " mandatory"))
            and not re.search(
                r"\b(?:i|you|we|never|always|should|shall|must|avoid|cannot|only|do|may|might|can)\b",
                m[1],
            )
            and not REQUEST.fullmatch(claim)
        ):
            return "presence", m[2], False, ""
    body = START.sub("", claim)
    forbidden = re.match(r"^(?:do not|never|avoid|not|cannot) ", body)
    if forbidden:
        body = body[forbidden.end() :]
    if re.search(
        r"\b(?:and|or|either|both|also|including|such as|not|never|may|can|instead of)\b", body
    ):
        return None
    if m := RESPONSE.fullmatch(body):
        subject = "reply " + (m[1] or "")
        value = m[2]
    elif m := OUTPUT.fullmatch(body) or PASSIVE.fullmatch(claim) or LANGUAGE.fullmatch(claim):
        subject, value = m[1], m[2]
    elif m := REQUEST.fullmatch(body):
        subject, value = m[1], m[2]
    elif m := USE.fullmatch(body):
        subject, value = m[2], m[1]
    elif m := re.fullmatch(r"(?:write|speak|communicate) in ([a-z]+)", body):
        subject, value = "reply", m[1]
    else:
        return None
    if value not in LANGUAGES:
        return None
    return (
        "language",
        " ".join(TOPIC_ALIAS.get(w, w) for w in subject.split()),
        bool(forbidden),
        value,
    )


def compare_special(a, b):
    # Requirements attached to two distinct deliverables cannot be assumed to share scope.
    if a.action == b.action == "presence":
        left, right = REQUIRES.fullmatch(a.clause), REQUIRES.fullmatch(b.clause)
        if left and right and left[1] != right[1]:
            return None
    if a.objects != b.objects or not a.objects:
        return None
    item = ", ".join(sorted(a.objects)[:6])
    if a.action == b.action == "language":
        if a.negative or b.negative:
            if a.negative != b.negative and a.choice == b.choice:
                return (
                    3.5,
                    "exact",
                    f"{a.choice.title()} is both required and forbidden for {item}.",
                )
            return None
        if a.choice == b.choice:
            return None
        if "default " in a.clause or "default " in b.clause:
            return (
                3.1,
                "language",
                f"The default and the requested language for {item} differ. Check whether an override is intended.",
            )
        return (
            3.5,
            "language",
            f"Different output languages for {item}: {a.choice.title()} and {b.choice.title()}. Check if a bilingual response is allowed.",
        )
    if "presence" not in (a.action, b.action) or a.negative == b.negative:
        return None
    other = b if a.action == "presence" else a
    if other.action == "presence":
        return 3.5, "exact", f"One instruction requires {item} and the other prohibits it."
    if other.action not in DELIVER:
        return None
    explanation = (
        f"{item.capitalize()} is required, but a step to supply it is prohibited. Check whether an existing copy meets the requirement."
        if other.negative
        else f"{item.capitalize()} is prohibited, but the other instruction asks for it."
    )
    return 3.25, "obligation", explanation

# Skill library

The desktop app opens directly in **Library**. It reads the supported skill folders on your computer, including the separate Codex system folder. **Cached plugins** is opt-in because old versions may still be present on disk. Choose **Open folder** to view another collection. Pick the folder containing the skill directories.

![A skill explanation with three selectable example requests](media/library.png)

## Find something useful

1. Search by name or by words in the skill description. Pick a skill to see its purpose and three suggested requests when a usable description is available.
2. Choose an example. **Copy prompt** copies just the selected text. Read it before giving it to an agent. **Test with Replay** ranks the request locally against the whole visible collection, including skills outside the current search filter. The selected skill gets no preference. A different skill can win, and no match is a valid result.
3. **Works with** distinguishes links found in Markdown from editorial workflow ideas and suggestions based on related topics. A suggested pairing does not establish compatibility. Open the other skill to inspect its role.
4. **Discover** spreads suggestions across different topics and skips skills you have already tested during this session. Closing the application clears this history.
5. **Source** shows the file path, the original description, how examples were prepared and scan notices. Open the selected collection in **Workspace** for a deeper review or an update comparison. **Quick tour** opens the bundled example.

## What happens locally

For supported topics with matching descriptions the library uses short editorial guides. For other skills it ranks sentences from the file with MiniLM, selects distinct examples and fills gaps with topic-based planning questions. Short descriptions may produce generic suggestions. Missing descriptions can leave a skill without examples.

Replay compares natural language and keywords, then reranks candidates with a local cross-encoder when available. Its result estimates which skill fits a prompt. It never launches the agent or runs skill code. With local AI disabled or unavailable, keyword matching remains available. The model may disagree with the agent’s own routing.

The source file is untrusted text. Examples are suggestions, not approvals to perform actions. Review external sharing, file changes and prerequisites before using any skill.

See [How Replay chooses a skill](ROUTING.md) for product families, named templates and requests that need clarification.

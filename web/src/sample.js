const examples = [
  [
    'accessibility',
    'Find barriers that make websites difficult to use with a keyboard or screen reader.',
    [
      'Check if someone can complete checkout using only a keyboard.',
      'Find missing labels for screen readers in the sign-up form.',
      'Review color contrast on the pricing page.',
    ],
    'Check focus order, screen reader labels and color contrast.',
  ],
  [
    'frontend-design',
    'Create responsive layouts and design reusable interface components for web applications.',
    [
      'Design a responsive dashboard for a finance app.',
      'Build a reusable navigation bar.',
    ],
    'Required: Read [Accessibility](../accessibility/SKILL.md) before designing.',
  ],
  [
    'web-testing',
    'Run browser tests for user flows with Playwright and investigate failing interactions.',
    [
      'Test the login flow in Chrome with Playwright.',
      'Investigate an intermittent browser test failure.',
    ],
    'Prerequisite: read ../accessibility/SKILL.md. See also [layouts](../frontend-design/SKILL.md).',
  ],
  [
    'performance',
    'Improve page speed, reduce bundle size and diagnose slow web pages.',
    ['Reduce the JavaScript bundle size on the checkout page.'],
    'See [performance metrics](../web-metrics/SKILL.md).',
  ],
  [
    'code-review',
    'Review pull requests and code changes for regressions and errors.',
    ['Review this pull request for regressions.'],
    'Requires [Web testing](../web-testing/SKILL.md).',
  ],
  [
    'release-notes',
    'Summarize changes in a release and draft a changelog for users.',
    ['Write release notes from the latest commits.'],
    'Required: [Release checklist](../release-checklist/SKILL.md).',
  ],
]
export const sample = examples.map(([name, description, prompts, body]) => ({
  path: name + '/SKILL.md',
  samplePrompts: prompts,
  text: [
    '---',
    'name: ' + name,
    'description: ' + description,
    '---',
    '',
    body,
    '',
    '## Example prompts',
    ...prompts.map((p) => '- ' + p),
  ].join('\n'),
}))

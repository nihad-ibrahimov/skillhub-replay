import { readFileSync, writeFileSync } from 'node:fs'
const packages = [
  'react',
  'react-dom',
  'scheduler',
  'lucide-react',
  '@fontsource-variable/inter',
  'fflate',
  'yaml',
]
writeFileSync(
  'src/notices.txt',
  [
    readFileSync('../LICENSE', 'utf8'),
    ...packages.map(
      (name) =>
        name +
        '\n\n' +
        readFileSync('node_modules/' + name + '/LICENSE', 'utf8'),
    ),
  ].join('\n\n'),
)

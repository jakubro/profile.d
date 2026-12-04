/** The profile.d docs site: its sidebar over the scaffold. */
import { defineSite } from './harness/define-site.mjs'

/** Ordered by what a reader needs first - a task before a contract, never alphabetically. */
const SIDEBAR = [
  {
    label: 'Start',
    items: [
      { label: 'What profile.d is', slug: 'index' },
      { label: 'Your first shell', slug: 'start' },
    ],
  },
  {
    label: 'Guides',
    items: [
      { label: 'Managing plugins', slug: 'guide/plugins' },
      { label: 'The hook lifecycle', slug: 'guide/lifecycle' },
      { label: 'What happens to your dotfiles', slug: 'guide/dotfiles' },
      { label: 'Writing a plugin', slug: 'guide/authoring' },
      { label: 'When something goes wrong', slug: 'guide/troubleshooting' },
    ],
  },
  {
    label: 'Plugins',
    items: [
      { label: 'autojump', slug: 'plugins/autojump' },
      { label: 'direnv', slug: 'plugins/direnv' },
      { label: 'hstr', slug: 'plugins/hstr' },
      { label: 'liquidprompt', slug: 'plugins/liquidprompt' },
      { label: 'mise', slug: 'plugins/mise' },
      { label: 'nvm', slug: 'plugins/nvm' },
      { label: 'pyenv', slug: 'plugins/pyenv' },
    ],
  },
  {
    label: 'Reference',
    items: [{ label: 'Hooks', slug: 'reference/hooks' }],
  },
  {
    label: 'Internal',
    collapsed: true,
    items: [
      { label: 'Architecture', slug: 'architecture' },
      { label: 'Guidelines', slug: 'guidelines' },
    ],
  },
]

export default defineSite({
  title: 'profile.d',
  base: '/profile.d',
  repository: 'https://github.com/jakubro/profile.d',
  sidebar: SIDEBAR,
})

/** The local ESLint plugin: the JSDoc layout, cast and one-subject-per-file rules, by rule name. */

import { narrowingCast, nestedCast } from './eslintCastRules.mjs'
import { inlineParamType, noteInJsdoc, oneLineJsdoc } from './eslintJsdocRules.mjs'
import { oneClassPerFile, oneComponentPerFile } from './eslintSubjectRules.mjs'

export default {
  meta: { name: 'local' },
  rules: {
    'one-line-jsdoc': oneLineJsdoc,
    'note-in-jsdoc': noteInJsdoc,
    'inline-param-type': inlineParamType,
    'nested-cast': nestedCast,
    'narrowing-cast': narrowingCast,
    'one-component-per-file': oneComponentPerFile,
    'one-class-per-file': oneClassPerFile,
  },
}

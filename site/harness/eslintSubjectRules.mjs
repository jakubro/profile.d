/** Local ESLint rules: one component, one class per file; `.concern-reasons.json` can accept more. */

import { existsSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'

import { TEST_FILE } from './eslintMatchers.mjs'

const REASONS_FILE = '.concern-reasons.json'
const PRIVATE_COMPONENT_LINES = 30
const COMPONENT_WRAPPERS = new Set(['memo', 'forwardRef'])
/** @type {Map<string, { mtimeMs: number, reasons: Record<string, { subjects?: string }> }>} */
const reasonCache = new Map()

const COUNTERS = [
  {
    plural: 'components',
    applies: /** @param {string} filename */ filename =>
      /\.[jt]sx$/.test(filename) && !TEST_FILE.test(filename),
    count: countedComponents,
  },
  {
    plural: 'classes',
    applies: /** @param {string} filename */ filename => !TEST_FILE.test(filename),
    count: countedClasses,
  },
]

export const oneComponentPerFile = oneSubjectPerFile(0)

export const oneClassPerFile = oneSubjectPerFile(1)

/**
 * @param {string} path
 * @returns {Record<string, { subjects?: string }>}
 */
function readReasons(path) {
  const { mtimeMs } = statSync(path)
  const cached = reasonCache.get(path)

  if (cached?.mtimeMs === mtimeMs) {
    return cached.reasons
  }

  const reasons = JSON.parse(readFileSync(path, 'utf8'))
  reasonCache.set(path, { mtimeMs, reasons })

  return reasons
}

/**
 * @param {string} filename
 * @returns {string}
 */
function subjectsReason(filename) {
  for (let dir = dirname(filename); ; dir = dirname(dir)) {
    const candidate = join(dir, REASONS_FILE)

    if (existsSync(candidate)) {
      const key = relative(dir, filename).replaceAll('\\', '/')

      return (readReasons(candidate)[key]?.subjects ?? '').trim()
    }

    if (dirname(dir) === dir) {
      return ''
    }
  }
}

/**
 * @param {any} expression
 * @returns {boolean}
 */
function isComponentValue(expression) {
  const value =
    expression?.type === 'TSAsExpression' || expression?.type === 'TSSatisfiesExpression'
      ? expression.expression
      : expression

  if (value?.type === 'ArrowFunctionExpression' || value?.type === 'FunctionExpression') {
    return true
  }

  const callee = value?.type === 'CallExpression' ? value.callee : null
  const name = callee?.type === 'MemberExpression' ? callee.property.name : callee?.name

  return COMPONENT_WRAPPERS.has(name)
}

/**
 * @param {string} name
 * @returns {boolean}
 */
function isComponentName(name) {
  return /^[A-Z]\w*$/.test(name) && /[a-z]/.test(name)
}

/**
 * @param {any} program
 * @returns {{ name: string, node: any }[]}
 */
function countedComponents(program) {
  const exportedNames = new Set()
  /** @type {{ name: string, node: any, exported: boolean }[]} */
  const found = []

  for (const statement of program.body) {
    const isExport =
      statement.type === 'ExportNamedDeclaration' || statement.type === 'ExportDefaultDeclaration'
    const declaration = isExport ? statement.declaration : statement

    for (const specifier of statement.specifiers ?? []) {
      exportedNames.add(specifier.local.name)
    }

    if (declaration?.type === 'Identifier') {
      exportedNames.add(declaration.name)
    } else if (declaration?.type === 'FunctionDeclaration' && declaration.id) {
      found.push({ name: declaration.id.name, node: declaration, exported: isExport })
    } else if (declaration?.type === 'VariableDeclaration') {
      for (const declarator of declaration.declarations) {
        if (declarator.id.type === 'Identifier' && isComponentValue(declarator.init)) {
          found.push({ name: declarator.id.name, node: declarator.init, exported: isExport })
        }
      }
    }
  }

  return found
    .filter(
      ({ name, node, exported }) =>
        isComponentName(name) &&
        (exported ||
          exportedNames.has(name) ||
          node.loc.end.line - node.loc.start.line + 1 > PRIVATE_COMPONENT_LINES),
    )
    .map(({ name, node }) => ({ name, node }))
}

/**
 * @param {any} program
 * @returns {{ name: string, node: any }[]}
 */
function countedClasses(program) {
  const errors = new Set(['Error'])
  /** @type {{ name: string, node: any }[]} */
  const counted = []

  for (const statement of program.body) {
    const declaration = statement.type.startsWith('Export') ? statement.declaration : statement

    if (declaration?.type !== 'ClassDeclaration' || !declaration.id) {
      continue
    }

    if (declaration.superClass?.type === 'Identifier' && errors.has(declaration.superClass.name)) {
      errors.add(declaration.id.name)
    } else {
      counted.push({ name: declaration.id.name, node: declaration })
    }
  }

  return counted
}

/**
 * @param {number} index
 * @returns {import('eslint').Rule.RuleModule}
 */
function oneSubjectPerFile(index) {
  const { plural, applies, count } = COUNTERS[index]

  return {
    meta: {
      type: 'problem',
      schema: [],
      messages: {
        several: `The file holds {{total}} ${plural} ({{names}}); keep one, or accept the file in ${REASONS_FILE} with a reason.`,
        stale: `${REASONS_FILE} accepts this file for several subjects, but it holds one; remove the entry.`,
      },
    },
    create(context) {
      const filename = context.filename.replaceAll('\\', '/')

      if (!applies(filename)) {
        return {}
      }

      return {
        /** @param {any} program */
        Program(program) {
          const counted = count(program)
          const accepted = subjectsReason(context.filename) !== ''

          if (counted.length > 1 && !accepted) {
            context.report({
              node: counted[1].node,
              messageId: 'several',
              data: {
                total: String(counted.length),
                names: counted.map(({ name, node }) => `${name}:${node.loc.start.line}`).join(', '),
              },
            })
          } else if (accepted && index === COUNTERS.findIndex(own => own.applies(filename))) {
            const several = COUNTERS.some(
              other => other.applies(filename) && other.count(program).length > 1,
            )

            if (!several) {
              context.report({ loc: { line: 1, column: 0 }, messageId: 'stale' })
            }
          }
        },
      }
    },
  }
}

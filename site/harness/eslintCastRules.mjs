/** Local ESLint rules for casts: none in a larger expression, none claiming a value is present. */

import { isTypeComment, TEST_FILE } from './eslintMatchers.mjs'

const NULL_CALLS = new Set([
  'querySelector',
  'getElementById',
  'closest',
  'find',
  'findLast',
  'get',
  'getItem',
  'getAttribute',
  'getContext',
  'match',
  'exec',
  'at',
  'pop',
  'shift',
])
const NULL_PROPERTIES = new Set([
  'target',
  'currentTarget',
  'relatedTarget',
  'body',
  'activeElement',
  'parentElement',
  'parentNode',
  'firstChild',
  'lastChild',
  'nextSibling',
  'previousSibling',
  'firstElementChild',
  'lastElementChild',
  'nextElementSibling',
  'previousElementSibling',
])
const FUNCTIONS = new Set(['FunctionDeclaration', 'FunctionExpression', 'ArrowFunctionExpression'])
const WHOLE_VALUE_PARENTS = new Set([
  'ExpressionStatement',
  'ReturnStatement',
  'ThrowStatement',
  'ExportDefaultDeclaration',
  'JSXExpressionContainer',
  'SpreadElement',
  'ArrayExpression',
])

/** @type {import('eslint').Rule.RuleModule} */
export const nestedCast = {
  meta: {
    type: 'suggestion',
    schema: [],
    messages: {
      middle:
        'A cast sits inside a larger expression; copy the value into a typed declaration first.',
      several: 'An expression carries several casts; split it into statements.',
    },
  },
  create(context) {
    /** @type {Map<any, any[]>} */
    const groups = new Map()

    /**
     * @param {any} node
     * @returns {boolean}
     */
    function wholeValue(node) {
      const parent = node.parent

      switch (parent.type) {
        case 'VariableDeclarator':
          return parent.init === node
        case 'AssignmentExpression':
          return parent.right === node
        case 'ArrowFunctionExpression':
          return parent.body === node
        case 'CallExpression':
        case 'NewExpression':
          return parent.arguments.includes(node)
        case 'Property':
          return parent.value === node
        default:
          return WHOLE_VALUE_PARENTS.has(parent.type)
      }
    }

    /**
     * @param {any} node
     * @returns {any}
     */
    function root(node) {
      let current = node

      while (
        current.parent &&
        !FUNCTIONS.has(current.parent.type) &&
        !/(Statement|Declaration|Declarator|Program|JSXExpressionContainer|ClassBody)$/.test(
          current.parent.type,
        )
      ) {
        current = current.parent
      }

      return current
    }

    return {
      ...onCasts(context, (node, comment) => {
        if (!wholeValue(node)) {
          context.report({ loc: comment.loc, messageId: 'middle' })
        }

        const key = root(node)
        groups.set(key, [...(groups.get(key) ?? []), comment])
      }),
      'Program:exit'() {
        for (const comments of groups.values()) {
          for (const comment of comments.slice(1)) {
            context.report({ loc: comment.loc, messageId: 'several' })
          }
        }
      },
    }
  },
}

/** @type {import('eslint').Rule.RuleModule} */
export const narrowingCast = {
  meta: {
    type: 'problem',
    schema: [],
    messages: {
      narrowing:
        'This cast claims {{what}} is present or narrower than it is; check it (an explicit throw naming what is missing, or instanceof) or tolerate its absence.',
      nonNull:
        'A non-null assertion claims the value is present; check it (an explicit throw naming what is missing) or tolerate its absence.',
    },
  },
  create(context) {
    if (TEST_FILE.test(context.filename.replaceAll('\\', '/'))) {
      return {}
    }

    const { sourceCode } = context

    return {
      ...onCasts(context, (node, comment) => {
        const what = nullProducer(sourceCode, node)

        if (what) {
          context.report({ loc: comment.loc, messageId: 'narrowing', data: { what } })
        }
      }),
      /** @param {any} node */
      TSAsExpression(node) {
        const what = isUnknownCast(node) ? null : nullProducer(sourceCode, node.expression)

        if (what) {
          context.report({ node, messageId: 'narrowing', data: { what } })
        }
      },
      /** @param {any} node */
      TSTypeAssertion(node) {
        const what = nullProducer(sourceCode, node.expression)

        if (what) {
          context.report({ node, messageId: 'narrowing', data: { what } })
        }
      },
      /** @param {any} node */
      TSNonNullExpression(node) {
        context.report({ node, messageId: 'nonNull' })
      },
    }
  },
}

/**
 * @param {import('eslint').SourceCode} sourceCode
 * @param {any} node
 */
function castComment(sourceCode, node) {
  if (node.parent?.type === 'ChainExpression') {
    return null
  }

  const open = sourceCode.getTokenBefore(node)
  const close = sourceCode.getTokenAfter(node)

  if (open?.value !== '(' || close?.value !== ')') {
    return null
  }

  const before = sourceCode.getTokenBefore(open, { includeComments: true })

  return before && isTypeComment(before) ? before : null
}

/**
 * @param {import('eslint').Rule.RuleContext} context
 * @param {(node: any, comment: any) => void} handler
 * @returns {import('eslint').Rule.RuleListener}
 */
function onCasts(context, handler) {
  const { sourceCode } = context

  return {
    /** @param {any} node */
    '*'(node) {
      const comment = castComment(sourceCode, node)

      if (comment) {
        handler(node, comment)
      }
    },
  }
}

/**
 * @param {any} node
 * @returns {boolean}
 */
function isUnknownCast(node) {
  return node.type === 'TSAsExpression' && node.typeAnnotation.type === 'TSUnknownKeyword'
}

/**
 * @param {any} expression
 * @returns {any}
 */
function unwrap(expression) {
  let current = expression

  while (current) {
    if (
      current.type === 'ChainExpression' ||
      current.type === 'TSNonNullExpression' ||
      isUnknownCast(current)
    ) {
      current = current.expression
    } else if (current.type === 'AwaitExpression') {
      current = current.argument
    } else {
      break
    }
  }

  return current
}

/**
 * @param {import('eslint').SourceCode} sourceCode
 * @param {any} node
 * @returns {boolean}
 */
function isCatchVariable(sourceCode, node) {
  /** @type {import('eslint').Scope.Scope | null} */
  let scope = sourceCode.getScope(node)

  while (scope) {
    const variable = scope.set.get(node.name)

    if (variable) {
      return variable.defs.some(definition => definition.type === 'CatchClause')
    }

    scope = scope.upper
  }

  return false
}

/**
 * @param {import('eslint').SourceCode} sourceCode
 * @param {any} operand
 * @returns {string | null}
 */
function nullProducer(sourceCode, operand) {
  const expression = unwrap(operand)

  if (expression?.type === 'Identifier' && isCatchVariable(sourceCode, expression)) {
    return `the catch variable ${expression.name}`
  }

  if (expression?.type === 'MemberExpression') {
    return !expression.computed && NULL_PROPERTIES.has(expression.property.name)
      ? `.${expression.property.name}`
      : null
  }

  if (expression?.type !== 'CallExpression') {
    return null
  }

  const callee = unwrap(expression.callee)

  if (
    callee?.type === 'MemberExpression' &&
    !callee.computed &&
    NULL_CALLS.has(callee.property.name)
  ) {
    return `${callee.property.name}()`
  }

  return null
}

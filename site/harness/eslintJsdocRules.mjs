/** Local ESLint rules for JSDoc layout: one-line blocks, notes above a block, inline parameter types. */

import { isTypeComment } from './eslintMatchers.mjs'

const ONE_LINE_TAGS = new Set(['type', 'import', 'typedef', 'satisfies'])
const LINE_DIRECTIVE = /^(?:biome-ignore|eslint[- ]|audit-ignore|@ts-|[A-Z][A-Z-]*:|([-=#*~])\1)/

/** @type {import('eslint').Rule.RuleModule} */
export const oneLineJsdoc = {
  meta: {
    type: 'layout',
    fixable: 'whitespace',
    schema: [],
    messages: {
      expand:
        'A one-line JSDoc block holds only @type, @import, @typedef or @satisfies; write the {{tag}} block as multi-line.',
    },
  },
  create(context) {
    const { sourceCode } = context

    return {
      Program() {
        for (const comment of sourceCode.getAllComments()) {
          const { loc } = comment

          if (
            comment.type !== 'Block' ||
            !loc ||
            !comment.value.startsWith('*') ||
            loc.start.line !== loc.end.line
          ) {
            continue
          }

          const text = comment.value.slice(1).trim()
          const tag = /^@([A-Za-z][\w-]*)/.exec(text)?.[1]

          if (!tag || ONE_LINE_TAGS.has(tag)) {
            continue
          }

          const line = sourceCode.lines[loc.start.line - 1]
          const indent = line.slice(0, line.length - line.trimStart().length)
          const alone =
            line.slice(0, loc.start.column).trim() === '' &&
            line.slice(loc.end.column).trim() === ''

          context.report({
            loc,
            messageId: 'expand',
            data: { tag: `@${tag}` },
            fix: alone
              ? fixer =>
                  fixer.replaceText(comment, ['/**', ` * ${text}`, ' */'].join(`\n${indent}`))
              : null,
          })
        }
      },
    }
  },
}

/** @type {import('eslint').Rule.RuleModule} */
export const noteInJsdoc = {
  meta: {
    type: 'layout',
    fixable: 'code',
    schema: [],
    messages: {
      fold: 'A line comment above a JSDoc block belongs in the block, as its description.',
    },
  },
  create(context) {
    const { sourceCode } = context

    /**
     * @param {any} comment
     * @returns {boolean}
     */
    function startsLine(comment) {
      const line = sourceCode.lines[comment.loc.start.line - 1]

      return line.slice(0, comment.loc.start.column).trim() === ''
    }

    return {
      Program() {
        for (const block of sourceCode.getAllComments()) {
          const { loc, range } = block

          if (
            block.type !== 'Block' ||
            !loc ||
            !range ||
            !block.value.startsWith('*') ||
            loc.start.line === loc.end.line ||
            !startsLine(block)
          ) {
            continue
          }

          /** @type {any[]} */
          const run = []
          let gap = 2
          let before = sourceCode.getTokenBefore(block, { includeComments: true })

          while (
            before?.type === 'Line' &&
            before.loc &&
            (run[0]?.loc ?? loc).start.line - before.loc.end.line <= gap &&
            startsLine(before)
          ) {
            run.unshift(before)
            gap = 1
            before = sourceCode.getTokenBefore(before, { includeComments: true })
          }

          const notes = run.map(comment => comment.value.replace(/^ /, '').trimEnd())

          if (!run.length || notes.some(note => LINE_DIRECTIVE.test(note))) {
            continue
          }

          const indent = sourceCode.lines[loc.start.line - 1].slice(0, loc.start.column)
          const [head, ...rest] = block.value.slice(1).split('\n')
          const opening = head.trim()
          const first = [opening, ...rest.map(row => row.replace(/^\s*\*?/, '').trim())].find(
            text => text !== '',
          )
          const description = [...notes, ...(first?.startsWith('@') ? [''] : []), opening]
            .filter((text, index, all) => text !== '' || index < all.length - 1)
            .map(text => (text ? ` * ${text}` : ' *'))
          const folded = ['/**', ...description, ...rest.map(row => row.replace(/^\s*/, ' '))]

          context.report({
            loc: { start: run[0].loc.start, end: run[run.length - 1].loc.end },
            messageId: 'fold',
            fix: fixer =>
              fixer.replaceTextRange(
                [run[0].range[0], range[1]],
                `${folded.join(`\n${indent}`)}*/`,
              ),
          })
        }
      },
    }
  },
}

/** @type {import('eslint').Rule.RuleModule} */
export const inlineParamType = {
  meta: {
    type: 'suggestion',
    schema: [],
    messages: {
      inline: 'A named function types its parameters in its own JSDoc block, not inline.',
    },
  },
  create(context) {
    const { sourceCode } = context

    /**
     * @param {any} node
     * @returns {boolean}
     */
    function isNamed(node) {
      const parent = node.parent

      if (node.type === 'FunctionDeclaration') {
        return true
      }

      return (
        (parent.type === 'VariableDeclarator' && parent.init === node) ||
        (parent.type === 'AssignmentExpression' && parent.right === node) ||
        ((parent.type === 'MethodDefinition' || parent.type === 'PropertyDefinition') &&
          parent.value === node)
      )
    }

    /** @param {any} node */
    function check(node) {
      if (!isNamed(node)) {
        return
      }

      for (const param of node.params) {
        const comment = sourceCode
          .getCommentsBefore(param)
          .find(candidate => isTypeComment(candidate))

        if (comment?.loc) {
          context.report({ loc: comment.loc, messageId: 'inline' })
        }
      }
    }

    return {
      FunctionDeclaration: check,
      FunctionExpression: check,
      ArrowFunctionExpression: check,
    }
  },
}

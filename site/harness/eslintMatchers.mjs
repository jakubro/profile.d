/** Patterns and checks the local ESLint rules read: test and spec paths, JSDoc type comments. */

export const TEST_FILE = /\.(test|spec)\.[cm]?[jt]sx?$|(^|\/)e2e\/(.*\/)?specs\//

/**
 * @param {{ type: string, value: string }} comment
 * @returns {boolean}
 */
export function isTypeComment(comment) {
  return (
    comment.type === 'Block' &&
    comment.value.startsWith('*') &&
    /@type\s*\{/.test(comment.value) &&
    !/@type\s*\{\s*const\s*\}/.test(comment.value)
  )
}

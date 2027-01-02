"""Turn the line counts of attribute.py into the labels opus, codex or unresolved.

opus: at least half of the lines occur in Claude edits, all of them by Opus 5.5, and fewer than half
only in Codex patches. codex: at least half occur in Codex patches. Everything else is unresolved."""
import json, sys

OPUS = ['claude-opus-5-5']


def label(d):
    half = (d['n'] or 1) / 2
    if d['claude_only'] + d['both'] >= half and d['codex_only'] < half and d['models'] == OPUS:
        return 'opus'
    return 'codex' if d['codex_only'] + d['both'] >= half else 'unresolved'


if __name__ == '__main__':
    for line in sys.stdin:
        d = json.loads(line)
        print(d['case'], 'lines', d['n'], 'claude', d['claude_only'], 'codex', d['codex_only'],
              'both', d['both'], 'models', d['models'], '->', label(d))

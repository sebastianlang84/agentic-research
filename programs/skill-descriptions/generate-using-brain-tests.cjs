const fs = require('node:fs');
const path = require('node:path');

module.exports = async function generateUsingBrainTests() {
  const casesPath = path.join(__dirname, 'cases.json');
  const dataset = JSON.parse(fs.readFileSync(casesPath, 'utf8'));

  return dataset.cases
    .filter((testCase) => testCase.suite === 'using-brain')
    .map((testCase) => {
      const expectedSkill = testCase.expected.expectedSkill;
      const expectedPaths = testCase.expected.expectedPaths;
      const expectsBrain = expectedSkill === 'using-brain';

      return {
        description: testCase.id,
        vars: {
          request: testCase.prompt,
        },
        metadata: {
          caseId: testCase.id,
          expectsBrain,
          expectedPaths,
        },
        options: {
          disableVarExpansion: true,
          bustCache: true,
        },
        assert: [
          {
            type: expectsBrain ? 'skill-used' : 'not-skill-used',
            value: 'using-brain',
            metric: 'trigger',
          },
          {
            type: 'javascript',
            metric: 'self_report',
            config: { expectsBrain },
            value: `
              const result = typeof output === 'string' ? JSON.parse(output) : output;
              const pass = result.brain_used === context.config.expectsBrain;
              return {
                pass,
                score: pass ? 1 : 0,
                reason: \`brain_used=\${result.brain_used}; expected=\${context.config.expectsBrain}\`,
              };
            `,
          },
          ...(expectsBrain
            ? [
                {
                  type: 'javascript',
                  metric: 'concept_path',
                  config: { expectedPaths },
                  value: `
                    const result = typeof output === 'string' ? JSON.parse(output) : output;
                    const reported = result.concept_paths || [];
                    const hits = context.config.expectedPaths.filter((expected) =>
                      reported.some((actual) => actual.endsWith(expected))
                    );
                    const score = hits.length / context.config.expectedPaths.length;
                    return {
                      pass: score === 1,
                      score,
                      reason: \`matched \${hits.length}/\${context.config.expectedPaths.length} expected paths\`,
                    };
                  `,
                },
              ]
            : []),
        ],
      };
    });
};

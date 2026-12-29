# From discovery to a product decision

Use the minimum detail needed for the requested decision. Preserve links between evidence, requirements, tests and outcomes. Do not open tickets or publish plans unless authorized.

## Decide what to test

- Identify the target user, recurring situation, expected result and current alternative. Separate evidence of a job from evidence that the proposed solution works or someone will pay.
- Compare options against the same outcome, adoption constraints, risk, delivery cost and opportunity cost. Include doing nothing. Name the assumption most likely to reverse the choice and a disconfirming observation. Treat unsupported estimates as unknown.
- Rank experiments by their ability to resolve consequential uncertainty with available time, materials and access. A ready demo may be an inexpensive test. A build decision also needs evidence about demand, repeatability, differentiation, cost to serve and willingness to commit.
- Where relevant, distinguish discovery, proposed work, commitments and work actually shipped. Mark dependencies, known decision owners and dates. A roadmap item or prototype is not proof of adoption.

## Define a useful spec

State the problem and source, intended change, boundaries and excluded work. Describe the normal path and the most consequential failure, recovery and human override. For each critical requirement specify an observable acceptance check on realistic inputs. Compare with the current alternative at equal quality. Reference the baseline, measurement window, target when justified and any safety or quality guardrail.

For a pilot, identify participants, permissions, version, test inputs and reference outcome. Capture end-to-end time, rework, errors and subsequent use where relevant. Specify what would justify continuing, revising or stopping. Distinguish proposed thresholds from agreed commitments and measured results.

For a delivery plan, connect requirements to milestones, unresolved questions, dependencies and verification. Keep the plan current when evidence changes. For stage-specific checks see [strategy](strategy.md) and for measurement see [metrics](metrics.md).

Method references: [Anthropic feature specs](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/skills/write-spec/SKILL.md), [OpenAI spec to implementation](https://github.com/openai/skills/blob/main/skills/.curated/notion-spec-to-implementation/SKILL.md).

# Credits and influences

[English](README.md) · [Українська](README.uk.md) · [Changelog](CHANGELOG.md)

Agent Harness grew out of the [per-project template](https://github.com/MSergW/agent-harness-template). Its [original credits](https://github.com/MSergW/agent-harness-template#credits) record where several of the working practices came from. Thank you to the authors and maintainers who made their work available to study.

## Ideas in the current workflow

| Source | What carried over |
| --- | --- |
| [Matt Pocock’s skills](https://github.com/mattpocock/skills) | The approach to [diagnosing bugs](core/skills/diagnose/SKILL.md) and working through unresolved decisions in focused rounds. The earlier template also drew on his domain modeling and retrospective skills. |
| [Felix Rieseberg’s essay on ambition and models](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/) | The four opening questions in [depth](core/skills/depth/SKILL.md). What might an expert add? What evidence did we examine? What can we reuse or simplify? What observable result would prove the change works? |
| [Robert C. Martin’s ub-mode](https://github.com/unclebob/ub-mode) | Challenge the underlying assumption when two fixes fail. Look for tests that pass even if the result is empty. |
| [Rai220’s crew_template](https://github.com/Rai220/crew_template) | A reference for organizing a specialist’s role and accumulated lessons together. See the [reviewer profile and cards](specialists/reviewer/). |
| [AGENTS.md](https://agents.md/) and the [Agent Skills specification](https://agentskills.io/specification) | Conventions for keeping project instructions in the repository and packaging a reusable skill with a SKILL.md entry point. |

## Projects we studied

These comparisons helped frame experiments and design questions. Some ideas remain proposals.

- [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) prompted a closer look at reuse. In [24 reviews](docs/plans/done/research-k20.md) we checked whether reviewers found an existing helper outside the diff and recognized when its behavior differed.
- [chaseai-yt/council](https://github.com/chaseai-yt/council) and [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) informed our study of external CLI responses, failure handling and the context available to a reviewer.
- [Lucas Meijer’s lplan](https://github.com/lucasmeijer/lucas-skills) and [phuryn/product-engineering](https://github.com/phuryn/product-engineering) explored how much an agent can learn from the project before asking the owner to make a decision.
- [AratKruglik/claude-sdlc](https://github.com/AratKruglik/claude-sdlc), [Cursor’s plugins](https://github.com/cursor/plugins) and [Testomat.io’s Lintobot](https://github.com/testomatio/lintobot) gave us examples of run reporting, evaluating rules and checking changed code.

## What grew out of daily use

The first template kept instructions beside each project. Maintaining many copies exposed a recurring cost. A change to a review rule had to be reconciled with local edits in every repository. That experience led to a shared checkout with separate project rules.

Other practices came from recurring problems in everyday work. Reviewing a diff in a fresh context helps challenge the original author's assumptions. A written handoff preserves what was verified and what remains uncertain. The [design decisions](docs/decisions.md) explain how these practices fit together.

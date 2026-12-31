# Agent Harness

[![CI](https://github.com/MSergW/agent-harness/actions/workflows/test.yml/badge.svg?branch=main&event=push)](https://github.com/MSergW/agent-harness/actions/workflows/test.yml?query=branch%3Amain)

[English](README.md) · **Українська** · [Довідник команд](docs/reference.md) · [Ліцензія MIT](LICENSE)

Agent Harness надає Codex, Claude Code та Antigravity спільні процедури для планування змін, відтворення помилок і перевірки коду. Кожен користувач установлює навичку один раз. У кожному проєкті діють власні інструкції, команди перевірки та правила погодження дій.

## Встановлення 2.1.0

Використовуйте Git і Python 3.9+ з SQLite FTS5. У Windows 10/11 установіть Git for Windows і CPython 3.13+ з командою `python.exe` у PATH. WSL не потрібен. Залиште копію репозиторію на місці, бо на неї вказує посилання на навичку.

### macOS, Linux, Git Bash

```bash
AH_ROOT="$HOME/.local/share/agent-harness/2.1.0"
git clone --branch v2.1.0 --depth 1 https://github.com/MSergW/agent-harness.git "$AH_ROOT"
cd "$AH_ROOT"
./bin/ah --version
./bin/ah install --clients codex --dry-run
```

За потреби в обох командах встановлення замініть `codex` на `claude`, `antigravity` або перелік клієнтів через кому. Перегляньте заплановані зміни й збережіть резервні копії наявних файлів за вказаними шляхами. Якщо біля посилання на навичку є **SKIP**, профілі цього клієнта залишаться без змін. У разі конфлікту окремого профілю можуть установитися лише деякі профілі. Усуньте конфлікти й повторіть попередній перегляд.

```bash
./bin/ah install --clients codex
```

### Windows PowerShell 5.1 / PowerShell 7

```powershell
$AH_ROOT = Join-Path $HOME ".local/share/agent-harness/2.1.0"
git clone --branch v2.1.0 --depth 1 https://github.com/MSergW/agent-harness.git $AH_ROOT
$AH = Join-Path $AH_ROOT "bin/ah.ps1"
& $AH --version
& $AH install --clients codex --dry-run
```

Перевірте шляхи, потім виконайте `& $AH install --clients codex`. Якщо політика блокує сценарії, див. [запуск через Python](docs/reference.md#windows).

Перевірте, чи є у виводі посилання на навичку й три профілі. Хуки проєкту необов’язкові. У [довіднику](docs/reference.md#installation) описано пробне встановлення в окремому каталозі й налаштування шляхів клієнтів.

## Перевірка встановлення

Відкрийте **новий сеанс клієнта** у знайомому проєкті. Спробуйте такий запит.

> Скористайся навичкою agent-harness. Визнач фактичний шлях до її SKILL.md і покажи, який файл спільних правил ти відкрив. Знайди команду перевірки проєкту та вкажи файл, де її визначено. Залиш файли без змін. Не надсилай зовнішніх запитів.

Шлях до навички має вести до `$AH_ROOT/entry/SKILL.md`, а шлях до спільних правил — до `$AH_ROOT/core/AGENTS.md`. Звірте відповідь з інструкціями проєкту. Для регулярного використання додайте до `AGENTS.md` проєкту вказівку на зразок цієї.

> Використовуй agent-harness для планування та перевірки. Дотримуйся правил перевірки й погодження дій у проєкті. Запитуй дозвіл перед передаванням будь-яких матеріалів зовнішнім сервісам.

## Вибір процедури

| Завдання | Процедура |
|---|---|
| Визначити, чи потрібна зміна | [Аналіз ідеї](core/skills/depth/SKILL.md) передбачає перевірку поточної поведінки. За потреби `ah-plan-critic` шукає контрприклад. |
| Спланувати кілька кроків | [Планування](core/skills/plan/SKILL.md) розділяє перевірку ідеї й оцінку запропонованих кроків. |
| Знайти причину помилки | [Діагностика](core/skills/diagnose/SKILL.md) починається з відтворення помилки й підготовки регресійного тесту. |
| Перевірити результат | [Перевірка](core/skills/verify/SKILL.md) поєднує тести проєкту з незалежним оглядом змін від `ah-reviewer`. Для питань безпеки залучайте `ah-security-reviewer`. |
| Завершити завдання | [Підготовка коміту](core/skills/git-commit/SKILL.md) допомагає відокремити зміни за завданням. [Передавання роботи](core/skills/handoff/SKILL.md) фіксує рішення й незавершені справи. |

Зовнішні запити `ask`, `review` та `plan-review` можуть передавати код постачальнику послуг і коштувати грошей. Під час огляду через CLI постачальник може читати відфільтровану копію проєкту навіть із параметром `--files`. Перш ніж надати дозвіл, перевірте, [які дані передаються](docs/reference.md#external-requests).

## Розробка Agent Harness

У Windows для тестових CLI потрібен Node.js. Запустіть `python -X utf8 -B -m unittest discover -s tests`. У macOS і Linux запустіть `make check` у корені репозиторію. Дивіться [поточний стан](PROGRESS.md), [ухвалені рішення](docs/decisions.md) та [ідеї](docs/plans/ideas.md).

# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- SKILL.md Step 0 / doctor.py: doctor fails "instructions" on any `$SKILL` mention in AGENTS.md, even prose (`` `$SKILL` = the directory... ``); the template's own line 3 trips it. Write `$(python tools/skill.py)` everywhere.

# The Manifesto, theatrical cut

This file holds the words on the one-page sheet at
`assets/downloads/overkill-hill-manifesto-one-page.pdf`. Every quoted line is
copied from the published manifesto at `/manifesto/`. The only added words are
"The full climb:" before the page address. The script sets straight quotation
marks and apostrophes as curly ones, which is the only change to the characters.

To change the sheet:

1. Edit the quoted lines below. Keep them word for word as the manifesto has them.
2. Run `node scripts/build-manifesto-sheet.mjs` to rebuild the PDF. It stops if
   the text runs past one page.
3. Run `python3 tests/test-manifesto-sheet.py`. It fails if a line no longer
   matches its principle in `site-src/pages/manifesto/index.main.html`, or if
   the PDF was built from older wording.

If the manifesto changes one of these lines, the same test fails. That is the
signal to update this file and rebuild the sheet.

## Opening

> Some people hear "overkill" and think waste. I hear discipline.

## Principles

### This Is Not Minimalism

> Mature simplicity is earned. Weak simplicity is deletion with better branding.

### The First Answer Is Usually a Draft

> The first answer is the material. It is ore, not steel.

### Words Are Infrastructure

> If the words are vague, the system inherits the fog.

### AI Is a Power Tool, Not a Priest

> I treat AI like a table saw. Powerful. Useful. Dangerous when handled casually.

### The Council Beats the Oracle

> The council is not there to vote. The council is there to reveal the shape of the problem.

### Diagrams Must Pay Rent

> A picture is only worth the words it saves, the ambiguity it kills, and the momentum it creates.

### Systems Need Soul

> Soul without systems becomes vibes. I want both.

### Joy Is Not the Enemy of Discipline

> Joy is not fluff. Joy is adoption strategy.

### Governance Is How Meaning Survives Scale

> Good governance does not kill creativity. It keeps creativity from becoming landfill.

### Build the Thing That Refuses to Flatten You

> The future is going to keep asking humans to compress themselves for machines. I am interested in the opposite.

### What OverKill Hill P³™ Actually Is

> It is about doing enough that the thing finally becomes what it was trying to be.

### The Line in the Concrete

> I would rather overbuild the scaffold than watch the roof collapse.

## Closing

> If that sounds like too much, you're standing on the wrong hill.

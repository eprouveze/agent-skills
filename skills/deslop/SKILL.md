---
name: deslop
description: "Remove AI writing patterns across 27 phrasing, rhythm, authenticity, and structural tells. Use on 'deslop this', 'clean up AI writing', 'check for AI patterns', 'remove AI tells', or 'content quality check'."
allowed-tools: Read, Edit, Grep, Glob
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "1.2.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
  filePattern: "*.mdx,*.md"
  priority: 50
---

# /deslop — AI Writing Pattern Removal

Strip AI-generated writing patterns from any prose or markdown file (or inline text).

## When to Use

- After drafting customer-facing prose (blog posts, emails, docs, landing pages)
- During automated or manual content QA before publishing or committing

## Two Layers: Style vs. Structure

Surface tells (#1–22) make prose *read* less synthetic, whereas **narrative structure** (#23–27) carries the deeper fingerprint (a 2026 UMD/Google DeepMind study on 61K stories found structure-only classifiers reach ~93% and barely budge under surface "humanizers"). Fix surface tells across all writing, and apply structural flags (#23–27) on essays, blog posts, and longform narrative (capped at `WARN`/`NOTE` rather than `BLOCK`).

**Do NOT add AI-detector-score gating:** commercial detectors disagree wildly and misclassify human prose at high rates. Use pattern checks instead.

## The 27 AI-Tell Patterns

### Phrasing Flags
| # | Pattern | Example | Fix |
|---|---|---|---|
| 1 | **Em-dashes** (`<=5`/file) | `"AI tools — especially X — are..."` | Rewrite with commas, colons, or two sentences |
| 2 | **Corrective antithesis** | `"It's not about X. It's about Y."` | State the positive claim directly |
| 3 | **Dramatic pivots** | `"But here's the thing"`, `"Here's the catch"` | Cut or transition naturally |
| 4 | **Soft hedging** | `"It's worth noting"`, `"It's important to remember"` | Delete the throat-clearing and state the point |
| 5 | **AI-tell words** | `delve`, `landscape`, `realm`, `tapestry`, `leverage` (verb), `paradigm`, `robust`, `utilize`, `synergy`, `elevate`, `foster`, `holistic`, `streamline`, `cutting-edge`, `game-changer`, `deep dive` | Replace with plain, concrete words |
| 19 | **Negation framing** | `"isn't just"`, `"goes beyond merely"`, `"more than just a"` | Say what it IS without setting up what it isn't |
| 20 | **"From X to Y" spans** | `"from startups to enterprises"` | Name the actual audience or cut the span |
| 21 | **"Whether X or Y"** | `"whether you're a developer or designer"` | Commit to an audience directly |

### Rhythm & Authenticity Flags
| # | Pattern | Example / Signal | Fix |
|---|---|---|---|
| 6 | **Staccato repetition** | 3+ consecutive clipped sentences | Mix short punches with longer explanatory sentences |
| 7 | **Cookie-cutter paragraphs** | Every paragraph has ~3 sentences, identical cadence | Match paragraph length to idea complexity |
| 8 | **Gift-wrapped endings** | `"In summary..."`, `"In conclusion..."`, `"The bottom line is..."` | Close on an insight or next action, not a recap |
| 9 | **Throat-clearing openers** | `"Let's explore"`, `"Let's unpack"`, `"In this article..."` | Start directly with the substance |
| 10 | **List-heavy structure** | Every section is bullets with no narrative prose | Use prose for flow; reserve lists for true enumerations |
| 11 | **Over-polished syntax** | Zero fragments, textbook cadence everywhere | Allow natural rhythm and occasional fragments |
| 12 | **Copy-paste metaphors** | Same metaphor repeated 3+ times | Vary phrasing or trust the reader once |
| 13 | **Overexplaining** | Defining obvious terms (`"Email — a digital message..."`) | Assume reader competence |
| 14 | **Generic examples** | `"Companies like [X] see results"` | Use concrete, specific details |
| 15 | **Superlative stacking** | `"Powerful, revolutionary, game-changing"` | One grounded claim beats three adjectives |
| 16 | **False balance** | Hedging every stance (`"While X has pros and cons..."`) | Take a clear, defensible position |
| 17 | **Transition abuse** | Starting paragraphs with `Moreover`/`Furthermore`/`Additionally` | Connect ideas through logic, not conjunctions |
| 18 | **Emoji/exclamation inflation** | Stacked `!` or decorative emojis | Max one `!` per piece; zero emojis unless brand voice asks |
| 22 | **Tricolon / rule of threes** | Compulsive 3-part parallel triplets (4+ per piece) | Vary list lengths (`2`, `4`, or single nouns) |

### Structural Flags (Longform Narrative / Essays)
| # | Pattern | Signal | Fix |
|---|---|---|---|
| 23 | **Theme over-explanation** | Narrator explains the moral mid-piece (`"what this really shows is..."`) | Cut explicit interpretation; let evidence speak |
| 24 | **Single-track plot** | Zero digressions; every thread neatly resolved | Keep one concrete detour or unresolved detail |
| 25 | **Body-sensation emotion** | `"tightening chest, cold sweat"` instead of naming feelings | Mix named emotions (`"she was afraid"`) with sensory detail |
| 26 | **Zero reader contact** | Never cites real specifics or addresses the reader | Ground with real references or direct address |
| 27 | **Flat escalation** | Same sentence pacing from paragraph 1 to paragraph 20 | Tighten pacing and raise stakes toward the close |

## Workflow & Greppable Checks

1. **Scan** single file (`deslop path/to/file.mdx`) or folder (`deslop --all`).
2. **Run greppable checks**, report counts, and review manual/structural patterns:
   ```bash
   grep -c '—' "$FILE"
   grep -iE "(It'?s not about|Not [A-Z].*\. (But|It'?s) )" "$FILE"
   grep -iE "(But here'?s the (thing|catch|kicker)|Here'?s what (most|many|few))" "$FILE"
   grep -iE "(It'?s worth (noting|mentioning)|It'?s important to (note|remember))" "$FILE"
   grep -iE "\b(delve|landscape|realm|tapestry|leverage[sd]?|paradigm|robust|utilize[sd]?|synergy|elevate[sd]?|foster|holistic|streamline[sd]?|cutting-edge|game-?changer|deep dive)\b" "$FILE"
   grep -iE "^(In (summary|conclusion)|To sum up|The bottom line|All in all|Ultimately,)" "$FILE"
   grep -iE "^(Let'?s (explore|unpack|dive|take a closer|break down)|In this (article|post|guide))" "$FILE"
   grep -iE "^(Moreover|Furthermore|Additionally|Consequently|Nevertheless|Nonetheless)" "$FILE"
   grep -iE "\b(isn'?t just|isn'?t simply|not just about|goes beyond merely|more than just a)\b" "$FILE"
   grep -iE "from (startups?|beginners?|small|large|simple|complex|novice|expert)" "$FILE"
   grep -iE "whether you'?re? (a |an )?\w+" "$FILE"
   ```
3. **Fix inline** pattern by pattern (never bulk-rewrite, which flattens voice) and re-scan.

## Severity Levels

| Level | Action | Patterns |
|---|---|---|
| **BLOCK** | Must fix before publish | Em-dashes above house cap (`>5`), throat-clearing (#9), gift-wrapped endings (#8) |
| **WARN** | Should fix | AI-tell words (#5 — advisory only, refresh per model generation), #2–4, #17, #19–21, #23, #27 |
| **NOTE** | Improve if helpful | #6–7, #10–16, #18, #22, #24–26 |

## Gotchas

- **Grep hits are signals, not auto-deletes:** `"robust"` or `"leverage"` can be literal engineering terms — rewrite only when used as vague filler.
- **Credit:** Adapted from Tahi's *12 Red Flags of AI Writing* (2026), Jejomar Contawe's *The Single Most Prevalent AI Writing Tell* (2026), and UMD/Google DeepMind's 2026 narrative-structure study.

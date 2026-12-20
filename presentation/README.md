# Final presentation

The 10-minute final presentation. This folder holds the deck, a template for the slides that are still empty, and the speech script.

| File | What it is |
| --- | --- |
| `WebPPL_final_presentation.pptx` | The deck, 12 slides. One person edits it. Please do not push changes to this file. |
| `WebPPL_final_presentation.pdf` | The same deck as a PDF, to look at in the browser. Exported from the `.pptx`; it is replaced whenever the deck changes. |
| `template_dataset_and_results.pptx` | Two finished slides to copy: a dataset slide and a results slide. |
| `speech_script.md` | The script for the slides that are finished. The same text is in the speaker notes. |

## Slides

| No. | Slide | State |
| --- | --- | --- |
| 1 | Title | done |
| 2 | Research question | done |
| 3 | WebPPL: one problem, two ways | done |
| 4 | Dataset 1: textbook problems | done |
| 5 | Dataset 2: Liar's Dice | empty |
| 6 | Dataset 3: Texas Hold'em | empty |
| 7 | Results 1: textbook problems | done |
| 8 | Results 2: Liar's Dice | empty |
| 9 | Results 3: Texas Hold'em | empty |
| 10 | Conclusion | empty, written last |
| 11 | Ongoing work: playing real games | table waits for new runs |
| 12 | Thank you and Q&A | done |

## How to add your slides

A `.pptx` is a binary file, so git cannot merge two people's edits to the same deck. Each experiment therefore gets its own small file, and the slides are merged into the deck at the end.

1. Download `template_dataset_and_results.pptx`.
2. Replace the content of its two slides with your experiment: one dataset slide and one results slide. Keep the slide size, fonts and theme.
3. Save it as `presentation/slides_liars_dice.pptx` or `presentation/slides_poker.pptx` and push it to **your own branch**.
4. Put what you will say in the speaker notes of each slide.

Each slide has about 45 seconds. The script is counted at about 130 words per minute, in simple spoken English.

## Style

The deck is plain on purpose. If you build your slides with an AI tool, give it this section and the template.

**Page**

- 16:9, 13.33 in wide and 7.5 in high. White background.
- Font: Arial. Code: Courier New, 14 pt.
- Left margin 0.7 in. Content sits between 1.7 in and 6.6 in from the top.

**Text**

- All text is black.
- Slide title: bold, 34 pt, top left (0.7 in from the left, 0.5 in from the top). Nothing under the title: no subtitle, no caption.
- Small headings: bold, 22 pt, black. No pill, tag or rounded shape around a heading.
- Body text: 18 to 20 pt.
- To make something stand out, use bold and deep blue `001A4D`. Use it only for the few things that must be seen: a key number, the question, the answer.
- No small print, footnotes or "next steps" boxes. Anything that only explains goes into the speech, not onto the slide.

**Boxes**

- A box goes only around an example or code: a rounded rectangle filled with `EAF3FB`, no outline.
- Main content has no box: headings, lists and result tables stand on the white page.

**Dataset slide** (see the template)

- Left: three blocks with the headings `Source`, `Construction`, `Question`, each followed by two or three lines.
- Right: one example problem in a box. It is shown, not read out.

**Results slide** (see the template)

- A small heading that names the measure and the order of the two numbers, for example `Accuracy (%): direct / WebPPL`.
- One table. One row per model, with the full model name (`Claude Sonnet 5.5`, not `Claude`). Two columns: `Thinking off` and `Thinking on`. Each cell holds both numbers as `direct / WebPPL`, and the higher one is bold and deep blue.
- Horizontal lines only: black 1.5 pt above the header, below the header and at the bottom; grey `B8C2CC` 0.75 pt between rows. Text 20 pt.
- Right of the table: one bold sentence with the main finding (22 pt), and at most two short lines under it.
- Leave confidence ranges, per-tier numbers, cost and error analysis for the report.

**Check before you push**

- Open the file in PowerPoint or WPS, not only in a preview. A preview can hide layout errors.
- Table cell margins: use about 0.1 in left and right. In `pptxgenjs` a margin array is read as inches unless its first value is 1 or more, so `[0, 8, 0, 8]` means 8-inch margins and stacks the text one character per line.

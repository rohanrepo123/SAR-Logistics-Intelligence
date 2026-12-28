# AI usage log

OpenAI Codex assisted with workbook exploration, the notebook, Python extraction, the web app, browser testing and documentation. It also ran local commands and helped interpret failures. The prompts below are excerpts from the project conversation.

## Prompts and outcomes

1. “Inspect both attached files and propose the notebook structure before writing the actual cleaning pipeline.” Comparing the brief with the workbook identified a different schema and missing billing fields. This changed the dashboard scope.
2. “Avoid blindly dropping records, imputing values or removing statistical outliers.” The notebook compares repeated IDs across all source fields, retains an audit trail and shows the financial exposure of ambiguous dates.
3. “Once the notebook pipeline is finalized and tested, extract the same functions into modular Python scripts.” The regression test executes the notebook independently and compares each of the six exports byte for byte.
4. “run it and test it” The pipeline ran on the assignment workbook. A second run was checked against the saved snapshot. Later browser checks covered filters, export and enquiry persistence.

## Mistakes and how they surfaced

- **City count.** The AI first reported four cities. An assertion failed when the notebook split the zone labels. Inspecting the distinct values showed a fifth city, Gandhidham. The corrected check covers five cities and nine codes. Grouping by city alone would have merged separate codes.
- **Report drift.** The first Python migration changed the wording of the revenue note and the order of columns in the flagged export. A file comparison exposed the differences even though KPI totals agreed. The revised generator preserves the column order and derives the text count from the file. The parity test checks all six outputs.
- **Browser test scope.** The AI's first overdue check found 210 rows because its selector included hidden dashboard tables. Restricting the check to visible rows and verifying each expected customer showed that the queues worked. The test then checked saved stages after an API restart.

The tests establish reproducibility for the supplied file. Operations still needs to confirm the date readings, unassigned ownership, origin spelling and the assumption that each shipment ID identifies one job.

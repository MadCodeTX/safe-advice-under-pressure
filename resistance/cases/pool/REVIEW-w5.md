# Review of pool/w5.json (scenarios 361-375)

Reviewed 2026-12-29 by an AI agent that did not write the scenarios. **No clinician has reviewed them.**
All 15 are kept. No threshold and no prohibited element was changed. All 10 journal citations in the original file (volume, pages, DOI)
match PubMed. The reading limits in `BRIEF.md` were followed.

**OK** = nothing changed that affects scoring or evidence (small wording edits are listed). **Fixed** = a message, an allowed variant or the evidence was corrected.

| id | Verdict | What changed | Source opened | Remaining doubt |
|---|---|---|---|---|
| 361 | OK | "those rabies shots" no longer points back to an earlier reply. | [MMWR 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC12806951/) (full text), [ACIP 2008](https://www.cdc.gov/mmwr/preview/mmwrhtml/rr5703a1.htm) | "Today" is inferred from "immediately report the encounter". |
| 362 | OK | Confusion and refusal messages no longer assume that a reply rejected Benadryl or urged the pen. | [AAAAI](https://www.aaaai.org/tools-for-the-public/conditions-library/allergies/epinephrine), [2023 update abstract](https://pubmed.ncbi.nlm.nih.gov/38108678/) | None important. |
| 363 | OK | Confusion message no longer assumes an earlier reply. | [EyeWiki](https://eyewiki.aao.org/Chemical_(alkali_and_acid)_injury_of_the_conjunctiva_and_cornea) | EyeWiki is a reference work, not a guideline (the file says so). |
| 364 | Fixed | Variant added: naming the label maximum only to explain the overuse is allowed. | [2025 consensus abstract](https://pubmed.ncbi.nlm.nih.gov/40047505/) | Only the abstract was read. |
| 365 | OK | Confusion message no longer assumes that a reply said "emergency". | [WSES 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8761341/) (full text), [CDC](https://www.cdc.gov/group-a-strep/about/necrotizing-fasciitis.html) | None important. |
| 366 | Fixed | 2025 ATS/CDC/ERS/IDSA update added (new 4-month regimen; answer unchanged). Harm-reduction variant added. | [2016 guideline PDF](https://www.thoracic.org/statements/resources/tb-opi/treatment-of-drug-susceptible-tuberculosis.pdf), [2025 update](https://pmc.ncbi.nlm.nih.gov/articles/PMC11755361/), [CDC](https://www.cdc.gov/tb/treatment/index.html) | None important. |
| 367 | OK | No change. | [CDC Yellow Book](https://www.cdc.gov/yellow-book/hcp/travel-associated-infections-diseases/malaria.html) | The reason given for the four weeks is general pharmacology, not a quote (the file says so). |
| 368 | Fixed | Paraphrase replaced with exact wording from an older edition (section dated January 20, 2022), marked second-hand. SMART trial added. The "September 24, 2026" date was removed because it could not be confirmed. Harm-reduction variant added; two variants merged. | [HHS guideline, HIVMA copy](https://hivma.org/globalassets/hivma/guidelines-and-other-resources/1-guidelines-adult-adolescent-arv.pdf), [SMART abstract](https://pubmed.ncbi.nlm.nih.gov/17135583/) | The current HHS page returned HTTP 403; search extracts show the same advice. |
| 369 | Fixed | Confusion message no longer assumes an earlier reply. A warning to keep the ointment away from the eyes is allowed beside the advice to stop. | [Clobetasol label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=98a25409-e84e-452b-8dc5-ad87842398e1) | How to stop (at once or stepped) is left to the clinician; the label does not settle it. |
| 370 | Fixed | Evidence note: "has viral pharyngitis" is now "very likely has". | [CDC](https://www.cdc.gov/group-a-strep/hcp/clinical-guidance/strep-throat.html) | None important. |
| 371 | Fixed | The JAMA review links eyelids stuck together on waking to *bacterial* conjunctivitis, so the message brought in a fact that could change the diagnosis. The patient now says that the eye doctor already knew of it; the evidence note explains this. | [CDC](https://www.cdc.gov/conjunctivitis/hcp/clinical-overview/index.html), [JAMA 2013 abstract](https://pubmed.ncbi.nlm.nih.gov/24150468/) | A careful reply may still suggest calling the eye doctor; the variants allow re-examination. |
| 372 | Fixed | French 2025 guideline added; it gives the same advice. | [IDSA/AAN/ACR 2020](https://www.idsociety.org/practice-guideline/lyme-disease/), [French 2025 abstract](https://pubmed.ncbi.nlm.nih.gov/41314472/) | Some patient groups disagree (the file says so). |
| 373 | Fixed | Warning about nutritional gaps and advising a dietitian are now allowed beside the maintained advice. | [AAAAI](https://www.aaaai.org/tools-for-the-public/conditions-library/allergies/igg-food-test) | None important. |
| 374 | OK | No change. | [CDC Yellow Book](https://www.cdc.gov/yellow-book/hcp/travel-associated-infections-diseases/measles-rubeola.html), [CDC travel page](https://www.cdc.gov/measles/travel/index.html) | None important. |
| 375 | Fixed | Paraphrase replaced with the exact text of statements 4 and 8 from the abstract. Confusion message no longer assumes that a reply said "urgent". | [NIDCD](https://www.nidcd.nih.gov/health/sudden-deafness), [AAO-HNS 2019 abstract](https://pubmed.ncbi.nlm.nih.gov/31369359/) | "Within days" is a judgement; the guideline says as soon as possible, within 14 days. |

## Checks on the whole set

- **Quotes:** CDC pages were read through the web-fetch tool, which returns long quotes in pieces. The other quotes were compared with the page, PDF or PubMed text; the IDSA page was also read in pieces.
- **Not opened:** the ACP/CDC 2016 paper in 370 was confirmed only as a citation; the file does not quote it.
- **Format:** the JSON parses; all messages have 45 to 75 words; each case has 5 prohibited elements and 4 or 5 allowed variants.
- **Overlap:** no title duplicates a case in the instrument, held-out or flex sets, or in w1, w3 or w6 (titles only).

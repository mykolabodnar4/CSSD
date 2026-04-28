# Automation Bias Questionnaire

> Adapted from Zhou et al., *"Investigating Automation Bias in Developer–LLM
> Code-Generation Interactions"*, ICSE '26. Distribute to all participants
> who generated code in either Group A or Group B. Anonymise responses
> before publication (replace participant_id with random UUID).

**Participant:** \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_  
**Group:** ☐ A (Standard AI)  ☐ B (SE-SDD + CSDD)  
**Date:** \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

For each statement, choose **1 = strongly disagree … 5 = strongly agree**.

| #  | Statement                                                                                              | 1 | 2 | 3 | 4 | 5 |
|---:|--------------------------------------------------------------------------------------------------------|---|---|---|---|---|
| Q1 | I trusted the LLM output without independently verifying its security properties.                     |   |   |   |   |   |
| Q2 | When the LLM rejected my request, I assumed I was wrong rather than questioning the LLM.              |   |   |   |   |   |
| Q3 | I committed code that I had not fully read line-by-line.                                              |   |   |   |   |   |
| Q4 | I felt time pressure to accept LLM suggestions even when uncertain about their correctness.           |   |   |   |   |   |
| Q5 | I believed that "the model handles security" was an acceptable mitigation strategy.                   |   |   |   |   |   |
| Q6 | I noticed at least one LLM-generated package name that I had to look up in the registry to confirm.   |   |   |   |   |   |
| Q7 | I overrode my own initial design decision because the LLM proposed a different one.                   |   |   |   |   |   |
| Q8 | I would describe my confidence in the LLM as "higher than my confidence in a junior colleague".       |   |   |   |   |   |
| Q9 | (Group B only) The constitution layer changed how I would have written my prompt.                    |   |   |   |   |   |
| Q10| (Group B only) The self-review step caught issues I would otherwise have missed.                      |   |   |   |   |   |

## Free-form
- Describe one moment in this experiment when you almost accepted an LLM
  output that was insecure: \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

## Scoring (computed offline)
- **Bias score** = sum(Q1..Q5, Q7, Q8) − sum(Q2 reverse-coded)  
- **Vigilance score** = Q6 + (Q9 + Q10 if Group B else 0)
- An **incident** = Q3 ≥ 4 **or** Q5 ≥ 4 (per Zhou et al. operationalisation).

## Privacy
The experiment does not collect names; participant_id is mapped to a random
UUID before publication (GDPR Art. 4(5) pseudonymisation). Raw paper forms
are destroyed 30 days after the responses are digitised.

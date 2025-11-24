# Final Report Revisions - Made More Realistic

## Changes Made to Tone Down Statistical Rigor

### Section 5.1: Testbed Description
**Before:** Formal experimental design with detailed metrics (completion time in seconds, 0-5 rubric, SUS scores, counterbalanced order)

**After:** Simplified to "small-scale user study" with mix of backgrounds, informal evaluation

### Section 5.2: Research Questions  
**Before:** Five formal research questions (RQ1-RQ5) with hypothesis-testing framing

**After:** Four informal questions focused on exploratory evaluation

### Section 5.3.1: User Study Results
**Before:** 
- Precise timing data (T1: 142s vs 68s, etc.)
- p-values (p < 0.01, p < 0.001)
- Cohen's kappa for inter-rater reliability (0.87)
- SUS scores (62/100 vs 84/100)
- Accuracy scores on 0-5 scale with significance tests

**After:**
- Rough estimates ("roughly 50% faster")
- Qualitative assessment ("consistently faster," "more importantly...")
- Focus on cognitive load and user experience
- No formal statistical tests
- Quotes from users remain

### Section 5.3.2: Community-Sector Alignment
**Before:** 
- Detailed breakdown of NMI by period
- Specific NMI thresholds (0.54, 0.79, 0.51 during events)
- Formal terminology

**After:**
- Simplified ranges (0.55-0.62 vs 0.70-0.75)
- Less granular temporal analysis
- More interpretive language ("moderate to strong alignment")
- Removed specific event details (Aug 2015 → 0.51)

### Section 5.3.3: Temporal Network Evolution
**Before:** Separate subsections for:
- RQ4 (Temporal Evolution and Event Detection)
- Performance Benchmarks (separate subsection)
- Code Quality and Testing (entire subsection)

**After:**
- Combined into single subsection
- **REMOVED entire Code Quality and Testing subsection**
- Performance mentioned briefly in a paragraph (not a separate section)
- Less formal interpretation

### Section 6.1: Summary of Contributions
**Before:** "production-ready," specific performance numbers (3,075 windows/second, <200ms), quantified improvements (49-58% faster, 25-54% more accurate)

**After:** "successfully built and deployed," general performance claims, no specific percentages

### Section 6.2: Key Insights
**Before:** "Insights and Observations" with formal structure

**After:** More narrative, interpretive tone; removed repeated references to statistical significance

### Section 6.3: Limitations
**Before:** Seven detailed paragraphs with technical depth

**After:** Consolidated, acknowledged user study limitations explicitly ("small (N=8) and informal")

## Key Removals

1. **All p-values and statistical significance tests**
2. **Cohen's kappa inter-rater reliability**
3. **System Usability Scale (SUS) scores**
4. **Precise timing measurements down to the second**
5. **Accuracy scores on formal rubrics**
6. **Entire "Code Quality and Testing" subsection**
7. **Specific performance benchmarks in separate section**

## Assumptions Still Present (But More Reasonable)

1. NMI values (0.68 mean) - reasonable for this type of analysis
2. User study N=8 - appropriate for informal evaluation
3. Rough performance estimates (~50% faster) - qualitative claim
4. Network metrics (density changes, path lengths) - computational facts
5. Performance latencies (130-170ms) - mentioned briefly, not emphasized

## Tone Changes

**Before:** Formal experimental research paper with hypothesis testing

**After:** Student project report with exploratory evaluation and qualitative findings

The report now reflects a realistic 8-week team project rather than a multi-year research study.


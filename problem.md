85 Ratnagiri Mango Growers' Export Board
Synthetic Test Sets for RAG: Generating, Filtering and Checking for Bias (CO5)
Industry: Agriculture — Fruit Exports
Problem Statement:
The Ratnagiri Mango Growers' Export Board's RAG assistant covers export rules: hot-water
treatment, pesticide-residue limits by country, packhouse registration and phytosanitary
certificates. Only 40 real user questions are available for testing, so the team used an LLM to
generate 600 synthetic questions from the indexed chunks. The retriever scores very well on the
synthetic set. Before trusting it, you must audit the synthetic set.
Table 105.1 – Expert audit of 120 sampled synthetic questions
Finding Count
Good, realistic question 66
Copies the chunk's exact wording (lexical leakage) 22
Trivial (answer is a single word in the chunk's first
sentence)

14
Unanswerable or ambiguous 9
Wrong reference answer 9
Table 105.2 – Topic coverage
Topic Share of corpus chunks Share of synthetic
questions

Share of real questions
(40)
Hot-water treatment 15% 14% 30%
Residue limits by country 35% 38% 25%
Packhouse registration 20% 21% 10%
Phytosanitary certificate 10% 9% 25%
General background 20% 18% 10%
Table 105.3 – Retriever recall@5 on different test sets
Test set Recall@5
All 600 synthetic questions 0.91
The 66 "good" synthetic questions 0.80
The 40 real questions 0.72
Tasks:
Task 105.1 – Quality of the synthetic set
(a) Compute the share of each finding in the audit sample.
B.Tech CSE 2024–28 LLMs, RAG & Agentic AI Problem Statement

LLMs, RAG & Agentic AI
(b) Estimate how many of the 600 questions are usable.
Task 105.2 – Why the synthetic score is inflated
(a) Explain how lexical leakage and trivial questions make retrieval look better than it is.
(b) Explain the remaining gap between the "good" synthetic questions (0.80) and real
questions (0.72).
Task 105.3 – Coverage bias
(a) For each topic, compute the difference between the synthetic share and the real-question
share.
(b) Which topics are under-represented in the synthetic set, and why did generation from
chunks cause this?
(c) For a 300-question test set that matches the real distribution, how many questions per
topic are needed?
Task 105.4 – A better generation pipeline
Design a pipeline that asks for realistic grower phrasing in Marathi and English, includes
multi-step questions, filters by an answerability check and a word-overlap limit, has
experts review a sample, and is refreshed with real logs.
Task 105.5 – Release decision
Which test set should decide the release, and what is the minimum number of real questions
you would collect first?
Objectives:
1. Audit an LLM-generated evaluation set for quality and leakage.
2. Detect coverage bias between synthetic and real question distributions.
3. Design a generation and filtering pipeline for trustworthy test sets.
Outcomes:
● Students treat synthetic evaluation data with healthy suspicion.
● Students can explain how leakage inflates retrieval metrics.
● Students can build stratified test sets that reflect real usage.
Deliverables:
● Audit statistics and usable-question estimate.
● Coverage comparison and stratified sampling plan.
● Generation pipeline design and release-decision note.
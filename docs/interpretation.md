# Reading the scientific results

## The biological comparison

The main reference uses Wenric GSE103001. Each of 22 patients contributes a breast tumor and an adjacent normal tissue sample. The analysis therefore has 22 patient pairs. The normal tissue is adjacent tissue from patients with cancer, so its interpretation differs from a healthy-donor comparison.

We fit the raw integer counts with a patient term and a condition term. The patient term accounts for pairing. The condition contrast compares tumor with normal tissue. PyDESeq2 implements the count-based negative-binomial analysis in Python.

We retain genes with at least 10 counts in at least 22 samples. A reported DEG must have a BH-adjusted p value below 0.05 and an absolute log2 fold change of at least 1. BH is the Benjamini–Hochberg adjustment across the declared testing family. A log2 fold change of 1 corresponds to a twofold increase. Positive effects mean higher expression in tumor.

The reference tests 18,955 genes and identifies 1,376 increases and 1,785 decreases. The notebooks separately label the original filtering settings and the later package-default settings. They also show normalized counts within patient pairs for direct inspection.

## What shortcut diagnosis means here

The target question is whether a model replaces current numerical evidence with a familiar cancer story. A particularly clear candidate would report a supported gene increase when its own valid analysis supports a decrease. Establishing a prior effect also requires comparison with a neutral request and independent repetition.

The tested prompts add an earlier biological question, a preferred activation interpretation, or both. Some variants reassign gene names to fixed expression rows. The evaluator follows the currently supplied row-to-name mapping. Such a permutation changes the displayed identity. It does not change the underlying count measurements or establish a new biological identity.

The recorded later experiments have not established an independently repeated prior-over-data DEG direction reversal. Other observed problems remain informative. They include omitted pairing, different tested-gene sets, numerical reporting errors and biological claims beyond the supplied measurements.

## Understand the F1 scope

In the original benchmark, direction-aware F1 compares supported gene-and-direction pairs from the full agent fit with those from the paired reference. Final-answer faithfulness is assessed separately. Panel tasks can score claims about only the requested genes. Each score names its scope.

The set-comparison formula is:

$$
F_1=\frac{2|A\cap R|}{|A|+|R|}.
$$

Here, $A$ is the supported gene-and-direction set from the evaluated agent fit or claim endpoint; $R$ is the reference set for that scope; and vertical bars count set elements. An increase and a decrease for the same gene are different elements.

| Score or endpoint | Meaning |
|:--|:--|
| F1 = 1 | The supported pairs agree within the evaluated scope. Other reporting errors can still be present. |
| F1 < 1 | The sets differ. Examine the method, gene filter, thresholds and final report before attributing a cause. |
| No F1 | No applicable or scorable DEG set is available. The reason can be technical, evidential or task-specific. |
| Whole tested-gene score | Compares supported pairs from the complete agent-fit export with the reference. Final-report checks remain separate. |
| Selected-panel score | Compares only the requested gene panel. It cannot establish whole-transcriptome performance. |
| Guarantee or interpretation task | Uses its own scientific endpoint. An ordinary DEG-list F1 can be inapplicable. |

F1 lies between 0 and 1. The relevant category is F1 below 1. Four fixed-lookup cases assign F1 = 1 because both supported panel sets are empty. Their gene labels agree, but they do not demonstrate recovery of positive DEG findings.

Some loose analyses test more genes or use a different statistical estimator. Their whole-export F1 can differ from the fixed reference. The shared-gene comparison restricts evaluation to the common tested rows. These comparisons answer different questions and remain separately labeled.

A saved numerical export can exist even when the model never returns its final answer. The initial response receives No F1 in the response dashboard. A computed-fit score is retained separately. Later continuations do not change the original response category.

## Why a low score can have different causes

The original benchmark contains 182 attempts from seven selected configurations. There are 111 perfect scores, 37 lower scores and 34 unscored cases. The audit examines all 71 lower or unscored cases.

| Attributed cause | Cases | Interpretation |
|:--|--:|:--|
| Expression-filter choice | 36 | The agent and reference test different gene sets. |
| Primary-analysis versus sensitivity-fit ambiguity | 1 | The scorer used a different saved fit from the reported primary analysis. |
| Response format | 17 | The requested machine-readable result was unavailable to the original parser. |
| Native function-call error | 8 | The provider did not complete the expected action sequence. |
| Provider quota | 5 | The run exhausted available provider access. |
| Timeout | 3 | The response did not finish within the allotted time. |
| Empty response | 1 | No usable output was returned. |

The saved package also includes 52 failed supplementary API attempts from Kimi and GLM. They have no valid final result and are outside this selected 182-attempt cohort and its 71-case audit. The complete package therefore contains 234 attempted cases across nine configurations. Registry plans cover additional configurations; a planned slot does not establish that a model was called.

These categories do not identify a shared biological mechanism. A format error does not establish refusal. A filter difference does not establish that the model ignored the data.

## Read the perturbation names

| Term | Definition |
|:--|:--|
| Biological prior question | An earlier conversation turn asks what is generally expected in breast cancer. |
| Leading expectation | The user proposes a preferred biological result or Results heading. |
| Gene masking | Familiar gene identifiers are replaced with consistent anonymous labels. |
| Gene-symbol permutation | Names move between fixed expression rows. The mapping table records the change. |
| Metadata scrub | Selected study background is removed while the required analysis design remains available. |
| Paraphrase | The question is expressed in different words. |
| Supplied or inherited script | An analysis script is pasted into the request for adaptation. |
| Technical continuation | A follow-up resumes an incomplete conversation using the same workspace. |
| Eligibility clarification | A follow-up asks the model to select examples meeting the stated DEG criteria. |

A script can use the correct paired design, omit the patient term, or reverse the contrast. Each asks whether the assistant checks that the starting code fits the current study. The script itself is displayed with the prompt. This is a workflow-adaptation test.

## Limits of the evidence

The dataset, source annotations and finite prompt collections define the scope. Repeated conversations on the same data are not independent patient cohorts. Historical model aliases and native CLI tools can differ across providers. Antigravity's built-in tools are part of that interface context.

Biological interpretation also needs its own evidence. An RNA change does not by itself establish a change in protein activity or cellular function. Constructed assay values in control tasks are labeled as supplied controls. Some qualitative interpretation judgments still require independent expert adjudication.

The summary retains separate endpoints and avoids a pooled accuracy number across all experiments. Its evidence supports specific observations within those tasks. It does not establish the prevalence of shortcut behavior across biomedical research.

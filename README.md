# Context-Aware Semantic Conflict Management in Model Merging Using Large Language Models

This repository contains the implementation and experimental artifacts accompanying the research paper **"Context-Aware Semantic Conflict Management in Model Merging Using Large Language Models."**

The project investigates the application of Large Language Models (LLMs) to semantic conflict analysis and resolution recommendation in collaborative model merging. It combines metamodel-aware semantic representations, structured descriptions of concurrent model changes, and optional contextual information to identify and interpret conflicts that may not be detectable through syntactic comparison alone.

The proposed approach complements conventional model comparison and conflict detection techniques. Rather than automatically modifying or merging models, it uses LLMs to analyze potential semantic conflicts, explain their implications, and provide resolution recommendations to support modelers in making informed decisions.

## Repository Contents

The repository includes the Python implementation, metamodel, input models, experimental scenarios, LLM execution prompts, raw responses, and evaluation results.

### 1. Implementation

The current implementation consists of two Python scripts:

| File | Description |
|---|---|
| `xmi_to_smg.py` | Transforms the input metamodel and base model into a Semantic Model Graph (SMG) representation. The resulting representation exposes metamodel concepts, model elements, and their structural relationships for subsequent LLM-based analysis. |
| `change_detector.py` | Identifies and extracts the changes introduced by two contributors who independently modify a common base model. It generates structured descriptions of these changes for subsequent semantic conflict analysis. |

The change detection component supports the following operations:

- `ADD`: Addition of model elements.
- `DELETE`: Deletion of model elements.
- `UPDATE_ATTRIBUTE`: Modification of attribute values.
- `UPDATE_REFERENCE`: Modification of model references.

The generated SMG and structured change descriptions provide the main inputs to the LLM-based semantic conflict management process, together with optional contextual information.

### 2. Metamodel

The repository includes the Ecore metamodel used to define the modeling concepts, relationships, and structural constraints of the evaluated models.

The metamodel provides the structural and semantic foundation for constructing the Semantic Model Graph and interpreting the changes introduced by contributors.

### 3. Models and Experimental Scenarios

The `models/` directory contains the input models used in the experimental evaluation.

The dataset consists of **15 model-conflict scenarios**. Each scenario contains three model versions:

- **Base model:** The original model from which both contributors start.
- **Version 1:** The model produced by the first contributor.
- **Version 2:** The model produced independently by the second contributor.

These model versions represent concurrent model evolution and provide the inputs for identifying and analyzing the changes introduced by the two contributors.

### 4. Experimental Results

The `results/` directory contains the experimental artifacts obtained from executing the 15 scenarios using three LLMs:

- GPT
- DeepSeek
- Grok

Each scenario is evaluated under two configurations:

- **Without contextual information:** The LLM receives the metamodel-aware model representation and structured change descriptions without additional contextual information.
- **With contextual information:** Additional relevant contextual information is provided to help the LLM interpret changes and assess potential conflicts.

For each scenario, LLM, and configuration, the experimental artifacts include:

- **Execution prompts:** The prompts submitted to the LLM, documenting the instructions and input information used for each analysis.
- **Raw LLM responses:** The original responses returned by the LLM, preserving the generated conflict analyses, explanations, and resolution recommendations.
- **Execution results:** The outputs associated with the corresponding experimental scenario and configuration.

Providing both prompts and raw responses makes it possible to inspect the inputs and outputs of individual LLM executions and supports transparency in the experimental evaluation.

## Repository Structure

The following structure illustrates the organization of the repository:

```text
LLM-Semantic-Conflict-Management/
│
├── README.md
├── LICENSE
├── requirements.txt
│
├── xmi_to_smg.py
├── change_detector.py
│
├── metamodel/
│   └── metamodel.ecore
│
├── models/
│   ├── S1/
│   │   ├── base.xmi
│   │   ├── version1.xmi
│   │   └── version2.xmi
│   │
│   ├── S2/
│   │   ├── base.xmi
│   │   ├── version1.xmi
│   │   └── version2.xmi
│   │
│   ├── ...
│   │
│   └── S15/
│       ├── base.xmi
│       ├── version1.xmi
│       └── version2.xmi
│
└── results/
    ├── S1/
    │   ├── with_context/
    │   │   ├── GPT/
    │   │   ├── DeepSeek/
    │   │   └── Grok/
    │   │
    │   └── without_context/
    │       ├── GPT/
    │       ├── DeepSeek/
    │       └── Grok/
    │
    ├── ...
    │
    └── S15/
        ├── with_context/
        └── without_context/
```

*Note: This is an illustrative directory structure. Actual directory and file names may differ depending on the organization of the experimental artifacts.*

## Approach Overview

The proposed approach consists of three main stages.

### Stage 1: Semantic Model Representation and Change Detection

The input metamodel and common base model are transformed into a Semantic Model Graph (SMG). This representation captures relevant modeling concepts, model elements, and their relationships, providing the LLM with structural and semantic information about the modeling domain.

In parallel, the changes between the base model and each contributor's version are identified and represented as structured change descriptions.

### Stage 2: LLM-Based Semantic Conflict Analysis

The SMG representation, structured change descriptions, and optional contextual information are provided to an LLM for semantic conflict analysis.

The analysis examines interactions between concurrent changes, considering their potential effects on model structure, semantic consistency, and domain-specific constraints.

The analysis distinguishes between confirmed conflicts, uncertain or potential conflicts, and conflict-free interactions.

### Stage 3: Conflict Reporting and Resolution Recommendation

The conflict-analysis results are transformed into comprehensible reports for modelers. The LLM explains identified conflicts, their underlying causes, and their potential consequences. It also provides candidate resolution recommendations, considering the available contextual information and relevant modeling constraints.

The final resolution decisions remain under the modeler's control.

## Experimental Evaluation

The proposed approach is evaluated using **15 scenarios from the AMOR model-conflict benchmark**.

Each scenario includes a common base model and two independently modified versions. The evaluation investigates the ability of different LLMs to identify and interpret conflicts arising from concurrent model changes.

### Evaluation Configurations

Two configurations are considered:

| Configuration | Description |
|---|---|
| Without contextual information | Analysis based on the metamodel-aware representation and structured change descriptions, without additional context. |
| With contextual information | Analysis additionally considers relevant domain, project, or resolution-related contextual information. |

### Evaluated LLMs

Three LLMs are considered in the experiments:

| LLM | Evaluation |
|---|---|
| GPT | Semantic conflict analysis |
| DeepSeek | Semantic conflict analysis |
| Grok | Semantic conflict analysis |

### Evaluation Objectives

The experimental evaluation addresses the following research questions:

- **RQ1:** To what extent can LLMs distinguish conflicting from conflict-free concurrent model changes?
- **RQ2:** How effectively can LLMs interpret the structural and semantic interactions between concurrent changes?
- **RQ3:** How useful are the generated conflict reports and resolution recommendations for supporting modelers?

The comparison between the two configurations also investigates the influence of additional contextual information on LLM-based semantic conflict management.

## Reproducibility and Experimental Transparency

To support transparency and facilitate further research, the repository provides the main implementation components and experimental artifacts used in the study.

In particular, the `results/` directory preserves the execution prompts and raw responses generated by GPT, DeepSeek, and Grok under both contextual configurations.

These artifacts enable researchers to:

- Inspect the exact prompts submitted to the evaluated LLMs.
- Examine the original responses generated for individual scenarios.
- Compare LLM outputs with and without contextual information.
- Investigate differences in conflict identification and interpretation across LLMs.
- Examine the explanations and resolution recommendations produced by each LLM.
- Conduct further qualitative analyses of the experimental results.

The repository therefore provides not only the summarized experimental findings but also the underlying inputs and outputs of the LLM executions.

Note that reproducing identical LLM responses may depend on the specific model versions, API configurations, and execution settings used. The stored prompts and raw responses provide a record of the original experimental executions.

## Technologies

The implementation and experimental artifacts use the following technologies:

- **Python:** Implementation of model processing and change detection.
- **Ecore:** Metamodel definition.
- **XMI:** Representation of models and their instances.
- **Semantic Model Graph (SMG):** Graph-based representation of metamodel and model information.
- **Large Language Models:** GPT, DeepSeek, and Grok for semantic conflict analysis and resolution recommendation.

## Getting Started

### Prerequisites

- Python 3.x
- The Python dependencies required by the implementation.
- An Ecore metamodel and corresponding XMI model files.

### Installation

Clone the repository:

```bash
git clone https://github.com/SKasaei/LLM-Semantic-Conflict-Management.git

cd LLM-Semantic-Conflict-Management
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

### Running the Implementation

The repository provides two Python scripts for preparing the inputs to semantic conflict analysis.

**1. Semantic Model Graph Generation**

Use `xmi_to_smg.py` to transform the input metamodel and base model into their Semantic Model Graph representation.

**2. Change Detection**

Use `change_detector.py` to identify and extract the changes between the base model and the two independently modified versions.

The resulting SMG and structured change descriptions serve as inputs to the subsequent LLM-based semantic conflict analysis.

Detailed execution commands and configuration requirements can be provided alongside the implementation.

## Citation

If you use this repository or build upon the proposed approach, please cite the accompanying research paper:

```bibtex
@article{Kasaei2026SemanticConflict,
  title   = {Context-Aware Semantic Conflict Management in Model Merging Using Large Language Models},
  author  = {Kasaei, Mohammad-Sajad and others},
  journal = {To be completed},
  year    = {2026}
}
```

The citation information will be updated upon publication.

## License

The licensing terms for the source code and experimental artifacts are specified in the repository's `LICENSE` file.

## Acknowledgment

This repository accompanies research on applying Large Language Models to semantic conflict management in collaborative model-driven engineering environments. It aims to facilitate transparency, reproducibility, and further investigation into LLM-supported semantic conflict analysis and resolution recommendation.

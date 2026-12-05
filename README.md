# Context-Aware Semantic Conflict Management in Model Merging Using Large Language Models

This repository contains the implementation and experimental artifacts accompanying the research paper **"Context-Aware Semantic Conflict Management in Model Merging Using Large Language Models."**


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

### 2. Models and Experimental Scenarios

The `models/` directory contains the input models and Ecore metamodel used in the experimental evaluation.

The dataset consists of **15 model-conflict scenarios**. Each scenario contains three model versions:

- **Base model:** The original model from which both contributors start.
- **Version 1:** The model produced by the first contributor.
- **Version 2:** The model produced independently by the second contributor.

These model versions represent concurrent model evolution and provide the inputs for identifying and analyzing the changes introduced by the two contributors.

### 3. Experimental Results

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

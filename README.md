# RTL Week 2 Assignment - Group B
**Program:** Asmicore Academic Engagement Program  
## Project Overview
This repository contains the Week 2 assignment for Group B. The project focuses on automated preprocessing, parsing, and analysis of SystemVerilog hardware designs using Python. It includes a complete directory structure for RTL files, automated scripts, generated outputs, and documentation for AMBA (AHB/APB) and SPI protocols.

## Repository Structure
* **`rtl/`**: Contains the SystemVerilog source files for the hardware designs.
    * `ahb/AMBA`: Contains the AHB and APB source files and testbenches.
    * `spi/SPI`: Contains the SPI source files and testbenches.
* **`scripts/`**: Python automation scripts used for analysis and preprocessing (e.g., `sv_preprocessor.py`, `clock_reset_analyzer.py`, `lexer_tokenizer.py`).
* **`outputs/`**: Generated reports, JSON files, and parsed data logs from the Python scripts.
* **`docs/`**: Project documentation, learning materials, and simulation waveform screenshots.

## Acknowledgments & Third-Party Code
The RTL source files utilized in this project for the various protocols were sourced and adapted from the following open-source repositories:

* **SPI Protocol RTL:** [Ammar-Bin-Amir/SPI](https://github.com/Ammar-Bin-Amir/SPI)
* **AMBA (AHB/APB) Protocol RTL:** [tom-urkin/AMBA](https://github.com/tom-urkin/AMBA)

## How to Run
To run the preprocessor script on the SystemVerilog files, navigate to the root directory and execute:
```bash
python scripts/sv_preprocessor.py

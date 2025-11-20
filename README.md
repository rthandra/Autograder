This project contains an automated Verilog autograder used to evaluate student implementations of an 8-bit ALU.
The Python script (autograde_verilog.py) extracts all submissions, compiles each .sv file using iverilog, runs a provided testbench, compares the output to correctoutput.txt, and records scores in csv.
The folder includes the testbench, expected output, and the generated grade report so the entire grading process is fully reproducible.

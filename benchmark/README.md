# How to run the benchmark

First make sure you have the datasets. You can automatically download them using the `download-datasets.sh` script.

*TODO:*
- create a benchmark script that runs a benchmark for each seperate file
- for `gen_puzzles` it might also be interesting to use `--count-solutions`, though that may take long
- decide, if `test.csv` or `train.csv` should be used. The latter is far bigger (~1G) than the former (~10MB). For now `test.csv` was chosen, the file can be changed later one without problem.

# Datasets

The datasets are very similar to the ones used in ![https://github.com/t-dillon/tdoku/tree/master/benchmarks](https://github.com/t-dillon/tdoku/tree/master/benchmarks). They are downloaded from hugging face ![https://huggingface.co/datasets/sapientinc/sudoku-extreme](https://huggingface.co/datasets/sapientinc/sudoku-extreme), containing most of the tdoku files. `gen_puzzles` is added for non-single solution problems.

All files except `gen_puzzles` follow the form `problem,solution`. `gen_puzzles` has just the problems instead, because there isn't just a single soltion (there may be 0 or even several 1000s).

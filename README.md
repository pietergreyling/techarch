# techarch

## Technical Architecture Notebook 

This repository documents Technical Architecture experiments.

### Contents

- [`projects/`](projects/projects.md) holds the experimental projects. Each experiment lives in its own folder with a README that explains the idea and how to run the code.

- [`projects/fitness-functions/`](projects/fitness-functions/README.md) is the first experiment. It explains what architecture fitness functions are and how they work, then demonstrates them on a small layered Python application. Four automated checks guard the architecture: layers only depend inwards, there are no cyclic dependencies, functions stay simple and modules stay small. A GitHub Actions workflow runs them on every pull request and on pushes to `main`.

### Sources

- [Building Evolutionary Architectures, 2nd Edition — Chapter 2, Fitness Functions (O'Reilly)](https://oreilly.com/library/view/building-evolutionary-architectures/9781492097532/ch02.html)

- [Building Evolutionary Architectures, second edition (Thoughtworks)](https://www.thoughtworks.com/insights/books/building-evolutionary-architectures-second-edition)
